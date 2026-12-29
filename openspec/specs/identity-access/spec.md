# identity-access Specification

## Purpose

让教师与管理员通过用户名和密码登录并持有 JWT 会话，按角色和班级归属访问后端资源；管理员在 P0 仅可读，所有权限在服务端校验，不存在幼儿或家长登录账号。

## Requirements

### Requirement: 用户名密码登录与 JWT 会话
`POST /api/auth/login` SHALL 校验 `username` 与密码（密码以 bcrypt 或 argon2 哈希保存），成功时返回 `access_token` 与用户信息（不含密码哈希）；`GET /api/auth/me` SHALL 需要有效 JWT 并返回当前用户与角色；无效或过期 JWT MUST 返回 401 `AUTH_REQUIRED`；被禁用账号 MUST 无法登录。

#### Scenario: 教师登录并获取当前用户
- **WHEN** 演示教师以正确用户名和密码调用 `POST /api/auth/login`
- **THEN** 返回 200 与 `access_token`，随后携带该 token 调用 `GET /api/auth/me` 返回 200 且角色为 `teacher`

#### Scenario: 错误密码统一失败
- **WHEN** 使用不存在的用户名或错误密码登录
- **THEN** 返回 401 与统一错误信息，不泄露账号是否存在

#### Scenario: 无效或过期 token
- **WHEN** 客户端携带缺失、篡改或过期的 JWT 访问受保护接口
- **THEN** 返回 401 `AUTH_REQUIRED`

### Requirement: 登录失败限流
同一登录标识的连续失败登录 SHALL 被限流：连续 5 次错误密码后，第 6 次请求 MUST 返回 429 `RATE_LIMITED`，且响应 MUST NOT 泄露账号是否存在。

#### Scenario: 第六次错误登录被限流
- **WHEN** 对同一用户名连续提交 6 次错误密码
- **THEN** 前 5 次返回 401，第 6 次返回 429 `RATE_LIMITED`，响应不区分账号是否存在

### Requirement: 教师班级归属与数据隔离
`GET /api/classes` SHALL 对教师仅返回其本人负责的班级，对管理员返回本园全部班级；教师访问不属于自己的班级或其资源时 MUST 返回 403 `FORBIDDEN` 且不泄露资源内容；未认证访问 MUST 返回 401 `AUTH_REQUIRED`。

#### Scenario: 教师只看到自己的班级
- **WHEN** 教师 A 调用 `GET /api/classes`
- **THEN** 返回结果仅包含教师 A 负责的班级，不包含教师 B 的班级

#### Scenario: 教师跨班访问被拒绝
- **WHEN** 教师 A 访问教师 B 班级下的活动
- **THEN** 返回 403 `FORBIDDEN`，响应中不包含该活动的内容

### Requirement: 管理员只读边界
P0 管理员角色 SHALL 可只读查看本园数据，但 MUST NOT 调用活动创建、修改、确认或归档等写接口；管理员调用写接口 MUST 返回 403 `FORBIDDEN`。系统 MUST NOT 提供幼儿账号、家长账号或幼儿登录入口。

#### Scenario: 管理员调用写接口被拒绝
- **WHEN** 管理员 token 调用创建或修改活动接口
- **THEN** 返回 403 `FORBIDDEN`，不产生任何数据变更

#### Scenario: 系统无幼儿与家长账号角色
- **WHEN** 检查用户角色集合与认证入口
- **THEN** 仅支持 `teacher` 与 `admin` 两种角色，不存在幼儿或家长登录接口
