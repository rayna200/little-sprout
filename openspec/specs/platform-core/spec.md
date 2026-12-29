# platform-core Specification

## Purpose

提供 LittleSprout 后端运行底座：加载并校验环境配置、初始化 SQLite 持久化 schema、输出统一错误与 request_id、记录脱敏日志与审计日志、提供健康检查和演示数据 seed/reset，使所有业务能力在一致、可审计且不采集幼儿个人信息的约束下运行。

## Requirements

### Requirement: 应用启动与环境配置校验
服务 SHALL 从环境变量加载配置（`APP_ENV`、`DATABASE_URL`、`JWT_SECRET`、`LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 等），并在启动时拒绝空值或默认值的 `JWT_SECRET`；当 `LLM_PROVIDER=deepseek` 且缺少必要配置时 MUST 拒绝启动；`LLM_PROVIDER=mock` 时 MUST 可离线启动。

#### Scenario: 默认 JWT 密钥被拒绝
- **WHEN** 服务以 `JWT_SECRET=change-me` 或空值启动
- **THEN** 启动失败并给出明确配置错误，服务不进入可请求状态

#### Scenario: mock 模式离线启动成功
- **WHEN** 服务以 `LLM_PROVIDER=mock`、非默认 `JWT_SECRET` 和可用 SQLite 路径启动
- **THEN** 服务启动成功且 `/api/health` 返回 200

### Requirement: P0 持久化数据模型范围
数据库初始化 SHALL 仅创建 P0 定义的 10 张业务表：`organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`、`resources`；系统 MUST NOT 创建 `children` 表或任何幼儿个体档案表，也不得提供采集幼儿姓名、人脸、声纹、生日、住址、健康/诊断信息的字段。

#### Scenario: 初始化后的表集合
- **WHEN** 新数据库完成初始化
- **THEN** 存在且仅存在 10 张 P0 业务表，不存在其他业务表（允许数据库自身管理表），不存在 `children` 表

#### Scenario: schema 唯一性与级联约束
- **WHEN** 检查各表约束
- **THEN** `users.username`、`parent_tasks.token_hash`、`parent_feedback.parent_task_id`、`resources.id` 为唯一，`activity_versions(activity_id, version_no)` 为唯一，且外键关系与 PRD v0.2 第 5 节（含 `resources`）一致

### Requirement: 统一错误格式与 request_id
所有 HTTP 错误响应 SHALL 使用统一结构 `{ "error": { "code": "...", "message": "...", "details": {...} }, "request_id": "..." }`；每个请求 MUST 获得可追踪的 `request_id` 并在响应中回传；错误响应 MUST NOT 包含堆栈、密钥、完整 prompt、完整 token 或其他班级数据。

#### Scenario: 未认证错误响应结构
- **WHEN** 未登录客户端请求 `GET /api/activities`
- **THEN** 返回 401，响应体包含 `error.code = "AUTH_REQUIRED"`、`error.message`、`request_id`，且不包含堆栈或内部路径

#### Scenario: 未知异常被封装
- **WHEN** 处理请求发生未预期异常
- **THEN** 返回统一错误结构与非 2xx 状态，响应中不含堆栈信息

### Requirement: 结构化日志脱敏
服务 SHALL 输出结构化日志，包含 `request_id`、路由/方法、用户与角色（如可用）、状态码、耗时与错误码；日志 MUST NOT 记录密码、JWT、家长 token、API key、完整 prompt、模型原始响应或幼儿个人信息。

#### Scenario: 业务请求日志字段
- **WHEN** 已登录教师调用业务 API
- **THEN** 产生一条包含 `request_id`、路径、用户/角色、状态码、`latency_ms` 的结构化日志

#### Scenario: 敏感信息不进入日志
- **WHEN** 登录、生成或审核请求被处理
- **THEN** 日志中不出现密码、JWT、API key、完整 prompt 或完整请求原文

### Requirement: 审计日志基础
服务 SHALL 在关键写操作与安全事件发生时写入 `audit_logs`（含 `org_id`、`actor_id`、`action`、`resource_type`、`resource_id`、`metadata_json`、`created_at`），`metadata_json` MUST 只保存摘要且不含密钥、JWT、明文 token 或儿童信息；只读请求 MUST NOT 写入审计日志。

#### Scenario: 写操作产生审计记录
- **WHEN** 教师成功执行保存、编辑、确认或归档活动
- **THEN** `audit_logs` 新增对应 action 的记录，包含操作者与资源 ID，且不包含敏感凭据

#### Scenario: 只读请求不写审计
- **WHEN** 已登录用户执行 `GET /api/classes` 或 `GET /api/activities`
- **THEN** 不新增 `audit_logs` 记录

### Requirement: 健康检查
`GET /api/health` SHALL 无需认证即可访问，返回服务存活状态、数据库可读状态、当前 LLM provider 模式及配置是否齐备（不回显任何密钥）、内容与安全规则版本；数据库不可读时 MUST 返回非 2xx 或明确的不健康状态。

#### Scenario: mock 模式健康检查
- **WHEN** 服务以 mock provider 正常运行且数据库可读
- **THEN** `GET /api/health` 返回 200，包含健康状态、数据库可读、`mock` 模式和规则/内容版本，不包含 API key

### Requirement: 演示数据 seed 与 reset
系统 SHALL 提供 `python -m app.seed` 与 `python -m app.seed --reset`：seed 创建演示园所、教师账号、管理员账号和至少 1 个使用通用标签（如“中班A”）且带 `age_band` 的班级；seed MUST 幂等，`--reset` MUST 仅重置演示数据且不引入任何幼儿个人信息。

#### Scenario: 重复执行 seed 幂等
- **WHEN** 连续执行两次 `python -m app.seed`
- **THEN** 演示园所、账号和班级数量不重复增加，账号可正常登录

#### Scenario: reset 重建演示数据
- **WHEN** 执行 `python -m app.seed --reset`
- **THEN** 演示数据被清空并按初始状态重建，数据库仍只包含 10 张 P0 表（含清空后的 `resources` 表）
