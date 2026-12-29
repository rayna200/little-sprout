# Proposal

## Why

`add-p0-foundation` 已完成教师侧“生成 → 审核 → 确认 → 归档”的后端闭环，但 P0 的核心价值还缺少家园共育段：教师无法把已确认活动发给家长，家长无法匿名查看与反馈，教师也无法看到本班任务分布。需要补齐匿名家长任务、反馈与班级汇总，并关闭 foundation 中延后的 ACL-05~09/12、FUNC-10、INJ-07 验收项。

## What Changes

- 教师侧家长任务 API：对 `approved` 活动创建匿名家长任务（32 字节随机 token，仅存 SHA-256 哈希，7 天过期，可撤销，任务绑定活动已确认版本），列出活动任务状态并撤销任务；所有写操作写审计日志。
- 家长公开 API：`GET /api/parent/tasks/:token` 返回活动标题、年龄段、家庭延伸任务、材料与安全提醒、当前反馈状态；`POST /api/parent/tasks/:token/feedback` 提交 `done / partial / not_done` + 可选 ≤300 字文本（每任务唯一 upsert）。
- 隐私与安全：家长响应严格字段白名单（不含组织/班级/教师/幼儿/内部 ID 信息）；无效、过期、已撤销 token 统一返回 404 `TASK_NOT_FOUND` 且响应一致；家长公开接口限流；请求日志对 token 路径脱敏；审计元数据不含 token/反馈正文。
- 班级匿名汇总 API：`GET /api/classes/:id/overview` 返回本班活动数、已确认数、任务数、任务状态分布（未查看/已完成/部分完成/未完成/已过期/已撤销）与最近反馈摘要（无排名/无儿童画像）。
- 更新配置与文档：新增家长接口限流配置项；同步修正 PRD §6.3 中“过期/撤销返回 410”与 §M5/§14.7/验收用例统一 404 的冲突（以 404 为准）。
- 建立/扩充 pytest 验收：覆盖 ACL-05~09、ACL-12、FUNC-10、INJ-07 及匿名响应、日志脱敏、过期/撤销不可区分、反馈唯一 upsert、版本快照等场景。

**不在本变更范围：** 前端 `/p/:token` 页面与教师端页面、管理端只读 API/页面、真实 DeepSeek provider、`evals/runner.py` 慢跑层报告、Docker、内容教研复核。

## Capabilities

### New Capabilities

- `parent-tasks`: 教师侧匿名家长任务创建/列表/撤销、token 生命周期（哈希存储、7 天过期、撤销、统一 404）、家长匿名查看与反馈 upsert、家长接口限流与日志脱敏。
- `class-overview`: 教师/管理员只读的班级匿名汇总：活动/确认/任务计数、任务状态分布与最近反馈摘要。

### Modified Capabilities

（无：现有 `activity-lifecycle` 已定义 `parent_task_count` 与活动归档不可变；本变更不改变既有行为契约。）

## Impact

- 新增/修改代码：`backend/app/core/security.py`（token 生成与哈希）、`backend/app/core/config.py`（家长限流配置）、`backend/app/services/parent_task_service.py`、`backend/app/services/rate_limit.py`（家长限流）、`backend/app/schemas/parent.py`（或等价 schema 文件）、`backend/app/api/parent_tasks.py`、`backend/app/api/parent.py`、`backend/app/api/classes.py`（overview 路由）、`backend/application.py`（注册路由/中间件 token 路径脱敏）、`backend/app/services/activity_service.py`（如复用序列化）。
- 新增 API：
  - `POST /api/activities/:id/parent-tasks`
  - `GET /api/activities/:id/parent-tasks`
  - `DELETE /api/parent-tasks/:id`
  - `GET /api/parent/tasks/:token`
  - `POST /api/parent/tasks/:token/feedback`
  - `GET /api/classes/:id/overview`
- 数据表：沿用既有 `parent_tasks`、`parent_feedback`、`audit_logs`，不新增表/不改动 9 表结构，不建 `children` 表。
- 配置：新增可选家长公开接口限流配置（默认 60 次 / 60 秒）；沿用 `PARENT_TASK_TTL_DAYS=7`。
- 文档：同步修正 `docs/PRD-v0.2.md` §6.3 的 410 文案为 404；更新 `backend/README.md`/`backend/tests/ACCEPTANCE_MAP.md`。
- 参考：`docs/PRD-v0.2.md` M5/M6/§5.2/§6.3/§6.4/§14.7~14.8、`docs/Architecture-v0.1.md` §5/§8/§13、`docs/Ethics-Threat-Model-v0.1.md` T-05/T-06/T-10/T-11/T-16、`docs/P0-Acceptance-Cases-v0.1.md` ACL-05~09/12、FUNC-10、INJ-07。
