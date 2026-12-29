# Spec Delta

## MODIFIED Requirements

### Requirement: 管理员只读权限边界
所有 `/api/admin/*` 端点 SHALL 仅允许已登录且角色为 `admin` 的用户访问；未认证 MUST 返回 401 `AUTH_REQUIRED`，教师或其他角色 MUST 返回 403 `FORBIDDEN`。管理端 MUST NOT 提供修改安全规则、硬阻断记录、既有活动、`content/` 生成内容、审计日志、家长反馈或账号的写接口；唯一受控例外为独立 `resources` 资源库的 CRUD（见 `admin-resources` 能力）。管理员访问结果 MUST NOT 包含密码、JWT、家长 token、API key 或完整 prompt。

#### Scenario: 未认证与教师访问被拒绝
- **WHEN** 未认证用户或教师调用任意 `/api/admin/*` 端点
- **THEN** 分别返回 401 `AUTH_REQUIRED` 与 403 `FORBIDDEN`

#### Scenario: 管理员只读访问成功
- **WHEN** 管理员调用 `GET /api/admin/overview`、`/audit-logs`、`/safety-rules` 或 `/content-sources`
- **THEN** 返回 200 且响应不含密码、token、API key 或完整 prompt
