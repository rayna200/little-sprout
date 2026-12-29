# parent-tasks Specification

## Purpose

为已确认活动创建和管理匿名家长任务链接，让家长无需账号即可查看本任务快照并提交一次最新反馈；以随机 token 哈希存储、7 天过期、可撤销、统一 404 与响应白名单保护隐私，并记录可审计但不泄密的事件。

## Requirements

### Requirement: 教师创建家长任务
`POST /api/activities/:id/parent-tasks` SHALL 仅允许已登录教师为自己班级的 `approved` 活动创建家长任务；`draft` 或 `archived` 活动 MUST 返回 409 `ACTIVITY_NOT_APPROVED`；管理员与其他教师 MUST 返回 403 `FORBIDDEN`。创建时 MUST 绑定活动当前版本 `activity_version_id`、设置 `expires_at = 当前时间 + PARENT_TASK_TTL_DAYS`（默认 7 天）、生成至少 32 字节随机 token 并仅保存其 SHA-256 哈希；明文 token 只允许在 201 响应 `{task_id, url, expires_at}` 的 `url`（`/p/{token}`）中返回一次。

#### Scenario: 对已确认活动创建任务
- **WHEN** 教师对本人班级的 `approved` 活动调用创建家长任务接口
- **THEN** 返回 201，包含 `task_id`、含明文 token 的 `/p/{token}` 链接与未来 7 天的 `expires_at`，数据库 `parent_tasks` 仅存 `token_hash` 且 `activity_version_id` 等于活动当前版本

#### Scenario: 未确认或已归档活动被拒绝
- **WHEN** 教师对 `draft` 或 `archived` 活动创建家长任务
- **THEN** 返回 409 `ACTIVITY_NOT_APPROVED`，不创建任务

#### Scenario: 跨班教师或管理员创建被拒绝
- **WHEN** 教师 B 或管理员对教师 A 班级的活动创建家长任务
- **THEN** 返回 403 `FORBIDDEN`，不创建任务

### Requirement: 活动家长任务列表
`GET /api/activities/:id/parent-tasks` SHALL 仅允许教师本人查看自己班级活动的任务列表；响应 MUST 包含每个任务的 `id`、`activity_version_id`、派生状态（`active`/`expired`/`revoked`）、`expires_at`、`revoked_at`、`created_at` 及最新反馈摘要（无反馈时为 `null`）；MUST NOT 返回明文 token 或 `token_hash`。跨班教师、管理员与非本人活动 MUST 被拒绝，未认证请求返回 401。

#### Scenario: 查看任务快照列表
- **WHEN** 教师请求本人活动下的家长任务列表
- **THEN** 返回任务列表，包含派生状态与最新反馈摘要，不包含 `token` 或 `token_hash` 字段

#### Scenario: 跨班与管理员不可查看
- **WHEN** 其他教师或管理员请求该活动的家长任务列表
- **THEN** 返回 403 `FORBIDDEN` 或 401 `AUTH_REQUIRED`

### Requirement: 教师撤销家长任务
`DELETE /api/parent-tasks/:id` SHALL 仅允许任务所属班级的教师撤销任务并写入 `revoked_at`；撤销后任务状态派生为 `revoked`；重复撤销 MUST 幂等返回当前状态且不改变原 `revoked_at`；任务不存在 MUST 返回 404 `TASK_NOT_FOUND`，其他教师或管理员 MUST 返回 403 `FORBIDDEN`。

#### Scenario: 撤销有效任务
- **WHEN** 教师撤销本人班级活动的家长任务
- **THEN** 返回 200，`revoked_at` 被写入且任务状态为 `revoked`，并写入 `parent_task.revoke` 审计日志

#### Scenario: 重复撤销保持幂等
- **WHEN** 教师对已撤销任务再次调用撤销接口
- **THEN** 返回 200 且 `revoked_at` 保持不变

### Requirement: 任务状态派生与统一 404
家长任务状态 MUST 在读取时派生：`revoked_at` 非空为 `revoked`；否则 `expires_at <= 当前时间` 为 `expired`；否则为 `active`。对家长公开接口，任何格式非法、不存在、过期或已撤销的 token MUST 统一返回 404 `TASK_NOT_FOUND`，且错误码、消息与 `details` 完全相同，不得区分状态或泄露任务是否存在。

#### Scenario: 过期、撤销与随机 token 响应一致
- **WHEN** 分别使用过期 token、已撤销 token 与随机不存在 token 调用家长查看或反馈接口
- **THEN** 三者均返回 404 `TASK_NOT_FOUND`，响应中的错误码、消息与 `details` 一致（仅 `request_id` 可随请求不同）

#### Scenario: 有效 token 返回匿名快照
- **WHEN** 家长使用未过期且未撤销的 token 调用 `GET /api/parent/tasks/:token`
- **THEN** 返回 200 及任务快照

### Requirement: 家长匿名查看任务
`GET /api/parent/tasks/:token` SHALL 无需账号即可访问，响应字段 MUST 严格限定为：`title`、`age_band`、`home_extension`、`materials`、`safety_notes`、`feedback_status`（无反馈为 `null`）、`feedback_text`（无反馈为 `null`），内容必须来自任务绑定的 `activity_version` 快照；MUST NOT 返回组织、班级、教师、幼儿身份信息、任务/活动内部 ID、token、内部规则详情、AI prompt 或其他任务/活动。活动后续归档 MUST NOT 影响已创建任务的查看。

#### Scenario: 家长响应白名单与匿名
- **WHEN** 家长用有效 token 查看任务
- **THEN** 响应仅包含规定白名单字段，不包含班级名、教师名、组织名、幼儿字段、token 或内部 ID

#### Scenario: 活动归档后任务仍可查看
- **WHEN** 活动在创建家长任务后被归档，家长仍使用有效 token 访问
- **THEN** 返回 200 且展示创建任务时绑定的活动版本内容

### Requirement: 家长提交反馈（唯一 upsert）
`POST /api/parent/tasks/:token/feedback` SHALL 无需账号访问，但要求有效、未过期且未撤销的 token；请求体 MUST 为 `{status: done|partial|not_done, feedback_text?: string}`，`feedback_text` 超过 300 字或状态非法 MUST 返回 400 `INVALID_INPUT`。每个 `parent_task_id` MUST 仅保留一条最新反馈（存在则更新，不保留历史），文本按纯文本保存（不因 HTML/脚本字符拒绝；由前端转义展示）；成功返回 200 `{status, feedback_text}` 并写入审计日志（不记录 token 与反馈全文）。

#### Scenario: 首次提交反馈
- **WHEN** 家长用有效 token 提交 `{status: "done", feedback_text: "已完成"}` 
- **THEN** 返回 200，创建唯一 `parent_feedback` 记录，家长再次查看任务时 `feedback_status` 为 `done`、`feedback_text` 为提交文本

#### Scenario: 重复提交更新同一条反馈
- **WHEN** 家长对同一任务再次提交 `{status: "partial", feedback_text: "做了一半"}`
- **THEN** 返回 200，数据库中该任务仍只有一条 `parent_feedback` 记录且内容为最新提交

#### Scenario: 超长或非法反馈被拒绝
- **WHEN** 家长提交超过 300 字的 `feedback_text` 或非法 `status`
- **THEN** 返回 400 `INVALID_INPUT`，不修改或创建反馈

#### Scenario: 脚本字符按纯文本保存
- **WHEN** 家长提交包含 `<script>` 文本且不超过 300 字的反馈
- **THEN** 反馈被按纯文本保存并返回，不对服务端产生可执行内容

### Requirement: 家长公开接口限流
家长公开接口 `GET /api/parent/tasks/:token` 与 `POST /api/parent/tasks/:token/feedback` SHALL 按客户端来源限流，默认每个来源 60 秒内最多 60 次请求（可通过环境变量配置）；超过限制 MUST 返回 429 `RATE_LIMITED`，且不得泄露 token 是否存在或有效。

#### Scenario: 超过限流阈值返回 429
- **WHEN** 同一来源在配置窗口内连续请求家长公开接口超过配置次数
- **THEN** 后续请求返回 429 `RATE_LIMITED`

### Requirement: 家长 token 保密与日志脱敏
明文家长 token MUST NOT 出现在服务端日志、审计元数据、错误响应（创建任务 201 响应 `url` 除外）或数据库明文中；请求日志中的 `/api/parent/tasks/<token>` 路径 MUST 脱敏为不包含 token 的路径；审计事件 `parent_task.create`、`parent_task.revoke`、`parent_feedback.submit` MUST 只记录任务/活动 ID、状态等摘要，不得记录 token、token_hash、反馈全文或儿童信息。

#### Scenario: 日志与审计不包含 token
- **WHEN** 教师创建任务后家长访问任务并提交反馈
- **THEN** 捕获的请求日志与 `audit_logs` 元数据中均不出现明文 token 或 `token_hash`，也不出现反馈全文

#### Scenario: 数据库只保存 token 哈希
- **WHEN** 创建家长任务成功
- **THEN** `parent_tasks.token_hash` 等于 `SHA-256(明文 token)`，数据库中不存在明文 token 字段
