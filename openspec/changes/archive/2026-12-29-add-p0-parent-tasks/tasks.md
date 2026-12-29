# Tasks

## 1. 配置、Token 与安全辅助

- [x] 1.1 在 `Settings` 新增 `parent_rate_limit_requests`（默认 60）与 `parent_rate_limit_window_seconds`（默认 60）并校验与 `parent_task_ttl_days` 均为正整数；更新 `.env.example` 与 `tests/test_config_platform.py` 覆盖默认值、环境变量覆盖与非法值拒绝（验证：配置单测通过）
- [x] 1.2 在 `core/security.py` 实现 32 字节随机 token 生成与 SHA-256 哈希辅助，在 `services/parent_task_service.py` 实现任务状态派生（active/expired/revoked）；新增单元测试断言 token 熵/长度、哈希稳定、过期边界与撤销优先（验证：新增单测通过）
- [x] 1.3 在请求日志中间件实现 token 路径脱敏（`/api/parent/tasks/<token>` → `/api/parent/tasks/[redacted]`，保留 `/feedback` 后缀）；验证：单测/接口测试断言日志中不含明文 token

## 2. 教师侧家长任务 API

- [x] 2.1 实现 `POST /api/activities/:id/parent-tasks`：仅教师本人班级 `approved` 活动可创建（draft/archived → 409 `ACTIVITY_NOT_APPROVED`，跨班/管理员 403），绑定当前 `activity_version_id`，TTL 来自配置，返回 201 `{task_id,url,expires_at}`，数据库仅存 `token_hash`，写 `parent_task.create` 审计（不含 token/hash）；验证：接口测试覆盖 ACL-05（draft/archived）、成功创建、哈希=sha256(token)、版本绑定与审计脱敏
- [x] 2.2 实现 `GET /api/activities/:id/parent-tasks` 与 `DELETE /api/parent-tasks/:id`：列表返回派生状态与最新反馈摘要且不含 token/token_hash；撤销写 `revoked_at` 且重复撤销幂等、仅首次写 `parent_task.revoke` 审计；跨班/管理员 403，任务不存在 404 `TASK_NOT_FOUND`；验证：接口测试覆盖列表字段/无 token、撤销/幂等、权限与审计

## 3. 家长公开接口、反馈与限流

- [x] 3.1 实现 `GET /api/parent/tasks/:token`：有效 active token 返回固定匿名白名单 `{title,age_band,home_extension,materials,safety_notes,feedback_status,feedback_text}`（内容来自绑定活动版本快照，活动归档后仍可查看）；无效/非法/过期/撤销统一 404 `TASK_NOT_FOUND` 且错误响应一致；验证：接口测试覆盖 ACL-06/07/08/09、归档后快照、响应不含身份/内部 ID/token
- [x] 3.2 实现 `POST /api/parent/tasks/:token/feedback`：请求校验（合法 status、`feedback_text` ≤300 字，超长/非法 400 `INVALID_INPUT`），按 `parent_task_id` 唯一 upsert，脚本字符按纯文本保存，返回 200 `{status,feedback_text}`，写 `parent_feedback.submit` 审计（不含 token/反馈全文）；验证：接口测试覆盖 FUNC-10、ACL-12、首次/重复提交单行更新、过期/撤销 404 与审计脱敏
- [x] 3.3 实现家长公开接口限流依赖（按客户端来源、默认 60 次/60 秒可配置）与 429 `RATE_LIMITED`，并验证 token 不在错误/日志/审计泄漏；验证：限流测试（调低阈值触发 429）、日志捕获与审计检查测试通过

## 4. 班级匿名汇总 API

- [x] 4.1 实现 `GET /api/classes/:id/overview` 的权限与计数：教师本人班级、管理员同园只读；401/403/404 处理；返回 `class_id`、`activity_count`、`approved_activity_count`、`parent_task_count`；只读不写审计；验证：接口测试覆盖权限与本班/跨班/管理员及计数正确
- [x] 4.2 实现 `task_status_distribution` 互斥分类（撤销 > 过期 > 反馈状态 > 未查看，六桶之和等于 `parent_task_count`）与 `recent_feedback`（本班最新反馈最多 10 条，倒序，字段白名单，无幼儿/身份/排名/诊断信息）；验证：接口测试覆盖各状态归类、总和不变式、反馈排序/上限与匿名边界

## 5. 集成回归与文档

- [x] 5.1 更新 `docs/PRD-v0.2.md` §6.3 中过期/撤销返回 410 的文案为统一 404 `TASK_NOT_FOUND`（与 §M5/§14.7/ACL-07~09 一致，仅此文案修正）；验证：检查 §6.3 不再出现 410 且其余 PRD 内容未改动
- [x] 5.2 更新 `backend/README.md`（新增接口、限流配置、演示步骤）与 `backend/tests/ACCEPTANCE_MAP.md`（ACL-05~09/12、FUNC-10、INJ-07 标记已覆盖并映射测试；保留剩余未覆盖项归属）；验证：文档与实际命令/测试一致
- [x] 5.3 运行完整 `backend` pytest 套件（既有 102 用例 + 新增用例）并核对验收映射；可选本地 uvicorn 冒烟验证“教师创建任务 → 家长查看/反馈 → 教师 overview 汇总”；验证：`pytest -q` 全绿且新验收项均有对应自动化测试

## Workflow follow-up

- 实现、评审与验收完成后，按 OpenSpec archive 流程归档本变更并把 delta specs 同步到 `openspec/specs/`。
- 归档后确认后续变更（管理端只读/evals、前端、DeepSeek provider、部署演示）仍在待办计划中。
