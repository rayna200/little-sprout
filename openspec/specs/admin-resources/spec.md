# admin-resources Specification

## Purpose

为管理员提供独立的资源库持久化与读写 API：以 SQLite `resources` 表作为管理端资源库的唯一真源，支持指南摘录、活动模板、参考资料（文本/链接）的搜索筛选、CRUD、版本号、`draft → reviewed`、归档与导入导出；权限、限流、错误处理统一走 gateway 层，写操作写审计日志，并保持既有只读边界不变。

## Requirements

### Requirement: resources 表与单一真源边界
系统 SHALL 新增 SQLite 表 `resources`（P0 第 10 张业务表）作为管理端资源库唯一读写存储，字段至少包含 `id`、`org_id`、`category`（`guideline_excerpt`/`activity_template`/`reference`）、`title`、`summary`、`body`、`url`、`age_band`（可空：`3-4`/`4-5`/`5-6`）、`theme`、`tags_json`、`source_note`、`status`（`draft`/`reviewed`/`archived`）、`version`（≥1）、`created_by`、`updated_by`、`created_at`、`updated_at`、`archived_at`；资源库 MUST NOT 自动复制/同步 `content/` 文件，`content/` 仍是生成/检索/安全规则的运行时唯一真源，生成与检索 MUST NOT 读取 `resources` 表。

#### Scenario: 表与单一真源初始化
- **WHEN** 新数据库完成初始化并加载 `content/`
- **THEN** 数据库包含 10 张 P0 业务表（含 `resources`）且无 `children` 表；`content/` 文件内容不变，生成检索只读取 `content/`

#### Scenario: 资源 CRUD 不改动 content 与生成数据
- **WHEN** 管理员在资源库新建/编辑/审核/归档/导入资源
- **THEN** 仅 `resources` 与 `audit_logs` 发生变化，`content/` 文件、既有活动与生成检索结果不受影响

### Requirement: 资源权限、组织隔离与网关集成
所有 `/api/admin/resources*` 端点 SHALL 仅允许已登录管理员访问：未认证返回 401 `AUTH_REQUIRED`，教师或其他角色返回 403 `FORBIDDEN`；数据 MUST 按管理员 `org_id` 隔离，访问其他组织资源 ID 统一返回 404 `RESOURCE_NOT_FOUND`。资源写接口 MUST 使用 `gateway` 鉴权依赖与 `gateway` 限流器（默认 60 次写/60 秒/管理员，可配置，超限 429 `RATE_LIMITED`），统一错误结构/request_id/异常处理 MUST 复用 `backend/app/gateway/`，不得新建独立中间件或异常处理器。

#### Scenario: 管理员/教师/未认证权限
- **WHEN** 管理员、教师、未登录用户分别访问资源库接口
- **THEN** 管理员成功，教师返回 403 `FORBIDDEN`，未登录返回 401 `AUTH_REQUIRED`

#### Scenario: 网关限流与错误格式
- **WHEN** 同一管理员在配置窗口内超过资源写接口限流阈值
- **THEN** 返回 429 `RATE_LIMITED`，响应包含统一 `error` 结构与 `request_id`

#### Scenario: 跨组织资源隔离
- **WHEN** org A 管理员访问 org B 的资源 ID
- **THEN** 返回 404 `RESOURCE_NOT_FOUND`，不返回资源内容

### Requirement: 资源创建与字段校验
`POST /api/admin/resources` SHALL 校验字段与资源类别后创建资源草稿（`category` 为 `guideline_excerpt`/`activity_template`/`reference`，字段边界与类别必需项按本要求场景），成功时生成 `res_` ID、`status=draft`、`version=1`、`archived_at=null`，返回 201 完整资源并写 `resource.create` 审计；非法输入 MUST 返回 400 `INVALID_INPUT`。

#### Scenario: 创建指南摘录草稿
- **WHEN** 管理员提交合法 `guideline_excerpt` 资源
- **THEN** 返回 201，资源状态为 `draft`、版本为 1，并存在 `resource.create` 审计记录

#### Scenario: 非法类别或字段被拒绝
- **WHEN** 提交未知 category、`guideline_excerpt`/`activity_template` 缺少 body、`reference` 同时缺少 body 与 url、非法非 `http/https` URL、超长字段（title>200、summary>500、body>5000、url>500、theme>50、source_note>500、tags>20 或单标签>30）、非法 age_band 或额外字段
- **THEN** 返回 400 `INVALID_INPUT`，不创建资源也不写业务数据

### Requirement: 资源列表搜索筛选与详情
`GET /api/admin/resources` SHALL 支持 `q`（在 title/summary/body/tags 中不区分大小写搜索）、`category`、`age_band`、`theme`、`status`、`include_archived`（默认 false，默认排除 `archived`）过滤与 `page`（≥1）/`page_size`（1–100，默认 20）分页，按 `updated_at` 倒序、ID 倒序返回 `{items,page,page_size,total}`；`GET /api/admin/resources/{id}` SHALL 返回单资源完整字段；读请求 MUST NOT 写审计日志；非法分页/筛选参数返回 400 `INVALID_INPUT`。

#### Scenario: 搜索与筛选分页
- **WHEN** 管理员按关键字、类别、年龄段、主题筛选资源并分页
- **THEN** 仅返回本组织匹配资源，分页总数正确，默认不包含归档资源

#### Scenario: 读取详情不写审计
- **WHEN** 管理员请求资源列表或详情
- **THEN** 返回 200 且 `audit_logs` 无新增记录

### Requirement: 资源编辑与版本递增
`PATCH /api/admin/resources/{id}` SHALL 局部更新允许的内容/元数据字段；成功 MUST 将 `version` 加 1、把 `status` 重置为 `draft`（`reviewed` 编辑后需重新审核）、更新 `updated_by`/`updated_at` 并写 `resource.update` 审计；归档资源编辑 MUST 返回 409 `RESOURCE_IMMUTABLE`；空更新或合并后非法返回 400 `INVALID_INPUT`。

#### Scenario: 编辑已审核资源重置草稿并递增版本
- **WHEN** 管理员审核资源为 `reviewed` 后再编辑其正文
- **THEN** 资源状态重置为 `draft`、`version` 从 1 变为 2，并写 `resource.update` 审计

#### Scenario: 归档资源不可编辑
- **WHEN** 管理员尝试编辑 `archived` 资源或提交空更新
- **THEN** 分别返回 409 `RESOURCE_IMMUTABLE` 或 400 `INVALID_INPUT`，资源不变

### Requirement: 资源审核与归档状态流转
`POST /api/admin/resources/{id}/review` SHALL 仅允许 `draft → reviewed`（版本号不变）并写 `resource.review` 审计，非 `draft` 返回 409 `RESOURCE_IMMUTABLE`；`POST /api/admin/resources/{id}/archive` SHALL 允许 `draft`/`reviewed → archived`、写入 `archived_at` 并写 `resource.archive` 审计，已归档再归档返回 409 `RESOURCE_IMMUTABLE`。

#### Scenario: 审核与归档状态流转
- **WHEN** 管理员先审核 `draft` 资源，再归档，随后尝试再次审核或归档
- **THEN** 状态依次为 `reviewed → archived`，后续审核/归档返回 409 `RESOURCE_IMMUTABLE`

### Requirement: 资源导入导出
`GET /api/admin/resources/export` SHALL 导出本组织资源 JSON：`{format_version:1, exported_at, resources:[{category,title,summary,body,url,age_band,theme,tags,source_note,status,version}]}`，默认仅导出非归档资源，`include_archived=true` 时包含 `archived_at`；`POST /api/admin/resources/import` SHALL 校验 `format_version=1` 与全部资源项（最多 100 项，规则同创建校验），全部通过后在一个事务内为每项创建新 `res_` 资源（强制 `status=draft`、`version=1`、忽略导入的 ID/状态/版本）并写 `resource.import` 审计；任一项非法 MUST 返回 400 `INVALID_INPUT` 且不写入任何资源。

#### Scenario: 导出后再导入
- **WHEN** 管理员导出本组织非归档资源，并把导出 JSON 导入同一组织
- **THEN** 导入成功创建对应数量的新资源，全部为 `draft`、`version=1`，原资源不变

#### Scenario: 非法导入全有或全无
- **WHEN** 导入批次中任意一项字段非法
- **THEN** 返回 400 `INVALID_INPUT`，`resources` 表不新增任何记录

### Requirement: 只读边界与资源写操作审计
资源 API MUST NOT 提供对 `safety_rules.yaml`、`audit_logs`、已确认活动、家长反馈、`content/` 文件或账号的写入口；资源 category 枚举之外类型（如 `safety_rule`/`activity`/`feedback`）MUST 被拒绝（400 `INVALID_INPUT`）；资源新建/编辑/审核/归档/导入 MUST 写入 `audit_logs`（`action` 为 `resource.create/update/review/archive/import`，`resource_type=resource`，含 `resource_id` 或导入数量，元数据不含正文全文/密钥/token/儿童信息）。

#### Scenario: 受保护资源不可经资源接口修改
- **WHEN** 尝试用资源接口创建类别为 `safety_rule` 或修改审计/已确认活动/家长反馈
- **THEN** 返回 400 或路由不存在（405/404），受保护数据保持不变

#### Scenario: 资源写操作产生审计
- **WHEN** 管理员依次创建、编辑、审核、归档资源
- **THEN** `audit_logs` 记录对应 admin actor、org、action、resource_id 与摘要元数据，且不含资源正文全文
