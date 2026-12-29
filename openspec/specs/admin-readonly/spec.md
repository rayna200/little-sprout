# admin-readonly Specification

## Purpose

为管理员提供 P0 最小只读运营接口（关键计数、最近安全阻断、审计日志、安全规则摘要、内容来源），按同园隔离数据并禁止修改受保护数据；唯一受控例外为独立 `resources` 资源库的 CRUD（见 `admin-resources` 能力），支持管理只读页面与运营检查。

## Requirements

### Requirement: 管理员只读权限边界
所有 `/api/admin/*` 端点 SHALL 仅允许已登录且角色为 `admin` 的用户访问；未认证 MUST 返回 401 `AUTH_REQUIRED`，教师或其他角色 MUST 返回 403 `FORBIDDEN`。管理端 MUST NOT 提供修改安全规则、硬阻断记录、既有活动、`content/` 生成内容、审计日志、家长反馈或账号的写接口；唯一受控例外为独立 `resources` 资源库的 CRUD（见 `admin-resources` 能力）。管理员访问结果 MUST NOT 包含密码、JWT、家长 token、API key 或完整 prompt。

#### Scenario: 未认证与教师访问被拒绝
- **WHEN** 未认证用户或教师调用任意 `/api/admin/*` 端点
- **THEN** 分别返回 401 `AUTH_REQUIRED` 与 403 `FORBIDDEN`

#### Scenario: 管理员只读访问成功
- **WHEN** 管理员调用 `GET /api/admin/overview`、`/audit-logs`、`/safety-rules` 或 `/content-sources`
- **THEN** 返回 200 且响应不含密码、token、API key 或完整 prompt

### Requirement: 管理员总览计数与最近安全阻断
`GET /api/admin/overview` SHALL 返回本园 `org_id`、`counts`（`classes`、`teachers`、`activities`、`approved_activities`、`parent_tasks`、`feedbacks` 计数）与 `recent_safety_blocks`（本园最近最多 10 条 `action=safety.blocked` 审计摘要，按 `created_at` 倒序），所有数据 MUST 限定在管理员所属组织内，不包含其他园数据或儿童/家庭身份信息。

#### Scenario: 本园计数与最近阻断
- **WHEN** 本园存在班级、教师、活动、家长任务与反馈，且发生过一次安全阻断
- **THEN** overview 返回对应非零计数，`recent_safety_blocks` 包含该 `safety.blocked` 审计的规则 ID 等摘要信息

#### Scenario: 园所隔离
- **WHEN** 管理员属于 org A 查询 overview
- **THEN** 响应计数与安全阻断不包含 org B 的数据

### Requirement: 管理员审计日志查询
`GET /api/admin/audit-logs` SHALL 仅返回管理员所属组织的审计日志，支持按 `action`、`resource_type`、`start_time`、`end_time` 过滤与 `page`/`page_size` 分页（默认 20，最大 100），按 `created_at` 倒序（并列按 ID 倒序）；每条 MUST 包含 `id`、`org_id`、`actor_id`、`action`、`resource_type`、`resource_id`、`metadata`（解析后的摘要对象）与 `created_at`；非法时间或分页参数 MUST 返回 400 `INVALID_INPUT`。

#### Scenario: 按 action 过滤并分页
- **WHEN** 管理员按 `action=parent_task.create` 查询审计日志
- **THEN** 只返回本园该 action 的记录，并按时间倒序分页返回 `items/page/page_size/total`

#### Scenario: 时间过滤与非法参数
- **WHEN** 管理员传入合法 ISO 时间区间过滤，或传入非法 `start_time`
- **THEN** 前者按区间过滤返回，后者返回 400 `INVALID_INPUT`

### Requirement: 只读安全规则与内容来源
`GET /api/admin/safety-rules` SHALL 返回当前 `engine_version`、Hard Block 规则摘要（ID/名称/消息）、Warning 规则摘要、内容红线摘要与年龄门阈值；`GET /api/admin/content-sources` SHALL 返回内容版本、模板来源列表与指南摘录来源元数据（来源 ID、标题、主题/年龄段、状态/版本、发布机构/年份/文号/标签/版权说明）。两者均为只读，不得暴露修改入口。

#### Scenario: 安全规则摘要
- **WHEN** 管理员请求 `/api/admin/safety-rules`
- **THEN** 返回 `engine_version=safety-rules-v0.1`、12 条 Hard Block、6 条 Warning、内容红线与三个年龄段阈值

#### Scenario: 内容来源列表
- **WHEN** 管理员请求 `/api/admin/content-sources`
- **THEN** 返回 12 个模板来源与 5 条指南来源元数据，不包含教材全文或儿童信息
