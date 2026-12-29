# Design

## Context

`add-p0-foundation` 已归档：9 张表（含 `parent_tasks`、`parent_feedback`、`audit_logs`）、统一错误/鉴权/审计/health、活动生命周期与 `parent_task_count` 字段已实现，现有 102 个 pytest 用例通过。需求依据见 `proposal.md`；行为契约见 `specs/parent-tasks` 与 `specs/class-overview`。PRD §6.3 表格写“过期/撤销返回 410”，但 §M5、§14.7、ADR-0002 与验收用例 ACL-07/08/09 一致要求 **404 `TASK_NOT_FOUND`**；本变更按 404 实现并在实施任务中同步修正该表格文案（C-01）。

## Goals / Non-Goals

**Goals:**

- 实现教师侧家长任务的创建/列表/撤销，以及家长匿名查看与唯一 upsert 反馈。
- 保证 token 只存 SHA-256 哈希、7 天过期、可撤销、无效/过期/撤销响应一致（统一 404），家长响应严格匿名白名单。
- 实现班级匿名汇总（计数、任务状态分布、最近反馈），不引入幼儿个体数据、排名或诊断。
- 家长公开接口限流；请求日志对 token 路径脱敏；审计元数据不含 token/反馈全文。
- 覆盖 ACL-05~09/12、FUNC-10、INJ-07，并保持既有 102 个测试绿色。

**Non-Goals:**

- 不实现前端 `/p/:token`、教师端/管理端页面；只返回 `/p/{token}` 链接供后续前端使用。
- 不实现管理端只读 API/页面、`evals/runner.py`、真实 DeepSeek、Docker。
- 不新增表、不建 `children` 表、不做浏览事件追踪、不做反馈历史版本。
- 不改变 `add-p0-foundation` 的 9 表结构；不修改已归档变更的 specs。

## Decisions

### 1. Token 生成、存储与保密

- 使用 `secrets.token_urlsafe(32)` 生成 32 字节随机 token（URL 安全、43 字符），使用 `hashlib.sha256(token.encode()).hexdigest()` 作为 `token_hash` 存储。
- 明文 token 只在创建任务的 201 响应 `url`（`/p/{token}`）中返回一次；之后无法找回，丢失只能撤销并新建任务（P0 可接受）。
- 请求日志对含 token 的路径脱敏：中间件将 `/api/parent/tasks/<任意段>` 记录为 `/api/parent/tasks/[redacted]`（保留其后的 `/feedback` 段），任何日志、错误响应、审计元数据均不记录明文 token 或 `token_hash`。
- 审计只记录 `task_id`、`activity_id`、`version_id`、状态等摘要；反馈审计只记 `status` 与 `has_text`，不记反馈全文。

### 2. 任务生命周期与权限

- 创建：`POST /api/activities/:id/parent-tasks`，仅教师本人班级且活动状态 `approved`；`draft`/`archived` 返回 409 `ACTIVITY_NOT_APPROVED`；跨班教师与管理员 403 `FORBIDDEN`；绑定 `activity_version_id = activity.current_version_id`；`expires_at = 当前 UTC 时间 + PARENT_TASK_TTL_DAYS`（默认 7 天，设置校验必须为正整数）；允许同一活动创建多个任务；返回 201 `{task_id, url, expires_at}`；写 `parent_task.create` 审计。
- 列表：`GET /api/activities/:id/parent-tasks`，仅教师本人；返回 `{tasks:[{id, activity_id, activity_version_id, status, expires_at, revoked_at, created_at, feedback:{status, feedback_text, created_at}|null}]}`，不返回 token/`token_hash`；跨班与管理员 403。
- 撤销：`DELETE /api/parent-tasks/:id`，仅任务所属班级教师；写 `revoked_at` 并返回 200 `{task_id, status:"revoked", revoked_at}`；重复撤销幂等（不改变原 `revoked_at`，不重复写审计）；任务不存在 404 `TASK_NOT_FOUND`；跨班教师与管理员 403。
- 派生状态：读取时按 UTC 时间比较——`revoked_at` 非空 → `revoked`；否则 `expires_at <= now` → `expired`；否则 `active`。不存 status 字段。

### 3. 家长公开接口与统一 404

- 公开接口不要求认证；token 查找先做 SHA-256 哈希再查 `token_hash` 唯一索引。
- 任何格式非法、不存在、已过期、已撤销 token 在 `GET /api/parent/tasks/:token` 与 `POST /api/parent/tasks/:token/feedback` 均抛出同一个 `AppError("TASK_NOT_FOUND", "任务不存在或已失效", status_code=404, details={})`，错误码/消息/details 完全一致（仅 `request_id` 按请求不同）。
- `GET /api/parent/tasks/:token` 200 响应白名单固定为 `{title, age_band, home_extension, materials, safety_notes, feedback_status, feedback_text}`；内容读取任务绑定的 `activity_version.content_json` 快照，不读活动当前状态，因此活动后续归档不影响查看；`feedback_status`/`feedback_text` 无反馈时为 `null`。
- `POST /api/parent/tasks/:token/feedback` 请求 `{status: "done"|"partial"|"not_done", feedback_text?: string}`；请求 schema `extra=forbid`，`feedback_text` 最多 300 字符，非法 status/超长 → 400 `INVALID_INPUT`；省略或 `null` 存为 `NULL`；文本按纯文本保存（不拒绝 `<script>` 等，后续由前端转义）；查询 `parent_feedback` by `parent_task_id`，存在则更新 `status`/`feedback_text`/`created_at`，不存在则 `pfb_` 新记录，保证每任务唯一一条；响应 200 `{status, feedback_text}`；审计 `parent_feedback.submit`（actor_id=None，org_id 来自活动）。
- 校验失败（400）不写审计；有效提交即使重复更新也写 `parent_feedback.submit`（正文仍不入审计）。

### 4. 家长接口限流

- 进程内滑动窗口限流器 `ParentRateLimiter`，key 为客户端来源（`request.client.host`，P0 不信任 `X-Forwarded-For`），同时覆盖家长 GET 与 feedback POST。
- 新增设置：`PARENT_RATE_LIMIT_REQUESTS`（默认 60）、`PARENT_RATE_LIMIT_WINDOW_SECONDS`（默认 60），要求均为正整数；写入 `.env.example`（可选配置）。超过阈值返回 429 `RATE_LIMITED`，在 token 查询前执行，避免泄露 token 是否有效。
- 单进程内存实现符合 P0 单实例演示约束；多实例需另立 ADR（Redis/网关限流）。测试可将阈值调小验证 429。

### 5. 班级匿名汇总

- `GET /api/classes/:id/overview`：教师本人班级或管理员同组织只读；未认证 401；跨班/跨组织 403 `FORBIDDEN`；班级不存在 404 `CLASS_NOT_FOUND`；只读不写审计。
- 响应 schema：
  ```json
  {
    "class_id": "cls_demo",
    "activity_count": 3,
    "approved_activity_count": 1,
    "parent_task_count": 2,
    "task_status_distribution": {
      "not_viewed": 0, "done": 1, "partial": 0, "not_done": 0, "expired": 1, "revoked": 0
    },
    "recent_feedback": [
      {"activity_id": "act_...", "activity_title": "...", "task_id": "ptask_...", "status": "done", "feedback_text": "...", "created_at": "..."}
    ]
  }
  ```
- 计数定义：`activity_count` 为 `classes.id` 下全部活动数（所有状态）；`approved_activity_count` 为当前 `status="approved"` 的活动数；`parent_task_count` 为这些活动下全部 `parent_tasks` 数（含过期/撤销）。
- 状态分布互斥优先级：`revoked`（`revoked_at` 非空）> `expired`（`expires_at <= now`）> 有反馈取 `done/partial/not_done` > `not_viewed`。P0 不记录浏览事件，`not_viewed` 代表未过期、未撤销且无反馈的有效任务；六桶之和必须等于 `parent_task_count`。
- `recent_feedback` 取本班所有任务的最新反馈（每任务一条），按 `parent_feedback.created_at DESC, id DESC` 最多 10 条；包含活动标题、任务 ID、反馈状态/文本/时间；不包含组织/班级/教师/幼儿身份字段、token 或内部规则。

### 6. 数据、错误码与配置

- 复用既有 `parent_tasks`、`parent_feedback`、`audit_logs` 表；`token_hash` 与 `parent_task_id` 唯一约束已存在；不新增迁移。
- 错误码沿用现有集合：`AUTH_REQUIRED` 401、`FORBIDDEN` 403、`CLASS_NOT_FOUND`/`ACTIVITY_NOT_FOUND`/`TASK_NOT_FOUND` 404、`INVALID_INPUT` 400、`ACTIVITY_NOT_APPROVED` 409、`RATE_LIMITED` 429。
- `Settings` 新增 `parent_rate_limit_requests`、`parent_rate_limit_window_seconds` 并校验 `> 0`；同时补 `parent_task_ttl_days > 0` 校验；`.env.example` 追加两个限流变量，现有 `backend/.env` 无这两个变量时使用默认值。

### 7. 文档与 PRD 冲突处理（C-01）

- 以 §M5/§14.7/ADR-0002/ACL-07~09 为准统一 404；实施时将 `docs/PRD-v0.2.md` §6.3 中 `GET /parent/tasks/:token` 的“过期/撤销返回 410”改为“无效/过期/撤销统一 404 `TASK_NOT_FOUND`”（仅此文案同步，不改其他契约）。
- 更新 `backend/README.md`（新增接口、限流配置、演示步骤）与 `backend/tests/ACCEPTANCE_MAP.md`（把 ACL-05~09/12、FUNC-10、INJ-07 移入已覆盖并映射测试；剩余未覆盖项为管理端只读/evals、真实 DeepSeek、前端/部署）。

### 8. 测试策略

- 新增 `tests/test_parent_tasks.py`（教师创建/列表/撤销、权限、token 哈希、版本绑定、审计）、`tests/test_parent_public.py`（匿名白名单、统一 404、过期/撤销、反馈 upsert/长度/纯文本、限流、日志脱敏）、`tests/test_class_overview.py`（权限、计数、状态分布互斥与总和、recent_feedback 排序/上限/字段、无排名/诊断字段）。
- 测试使用独立临时 SQLite 与 `app_factory`；需要过期/撤销场景时通过 API 撤销或直接更新 `expires_at`/`revoked_at`（UTC ISO）；限流测试通过 `app_factory(parent_rate_limit_requests=..., parent_rate_limit_window_seconds=...)` 覆盖配置。
- 回归要求：既有 102 个用例全部保持通过；新增用例映射到 ACL-05~09、ACL-12、FUNC-10、INJ-07 及日志/审计脱敏要求。

## Risks / Trade-offs

- **明文 token 只显示一次**：丢失无法恢复 → 提供撤销并重新创建；在响应/README 说明，不提供查询明文接口。
- **限流按客户端 IP**：NAT 后多家长共享 IP 可能共享额度 → 阈值默认 60/60s 足够 P0 演示且可配置；单进程重启清零，后续多实例需外部限流（另立 ADR）。
- **未查看语义**：P0 不记录浏览事件，`not_viewed` 实为“无反馈的有效任务” → 在 design/README 明确，避免误读为真实打开率。
- **URL token 可能进入浏览器历史/Referer** → 仅返回相对路径供后续前端使用；7 天过期、可撤销、响应匿名、限流与日志脱敏降低风险，不宣称绝对防转发（与 PRD T-06 一致）。
- **反馈按纯文本保存**：不拒绝 HTML 字符，后续前端必须默认转义且禁用 `dangerouslySetInnerHTML`（前端变更验收项）。
- **PRD §6.3 旧文案**：若实施时未同步修正会与实现冲突；已作为本变更文档任务明确列出。

## Migration Plan

无数据库 schema 迁移。实施顺序：配置/安全辅助 → 教师任务 API → 家长公开 API 与限流/日志脱敏 → 班级汇总 → 测试与文档同步；完成后运行完整 pytest、更新 ACCEPTANCE_MAP/README、修正 PRD §6.3 文案并归档变更。回滚：删除本变更新增的 routes/services/schemas/tests 并回退配置/文档提交；表已存在无需回滚。

## Open Questions

- 是否需要在未来记录页面浏览事件以区分“已查看未反馈”和“未查看”？P0 不做，若需要另立变更。
- 管理端是否需要只读查看家长任务列表/反馈？当前按 PRD §6.3 权限仅教师可访问，留待管理端只读变更评估。
