# Spec Delta

## MODIFIED Requirements

### Requirement: P0 持久化数据模型范围
数据库初始化 SHALL 仅创建 P0 定义的 10 张业务表：`organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`、`resources`；系统 MUST NOT 创建 `children` 表或任何幼儿个体档案表，也不得提供采集幼儿姓名、人脸、声纹、生日、住址、健康/诊断信息的字段。

#### Scenario: 初始化后的表集合
- **WHEN** 新数据库完成初始化
- **THEN** 存在且仅存在 10 张 P0 业务表，不存在其他业务表（允许数据库自身管理表），不存在 `children` 表

#### Scenario: schema 唯一性与级联约束
- **WHEN** 检查各表约束
- **THEN** `users.username`、`parent_tasks.token_hash`、`parent_feedback.parent_task_id`、`resources.id` 为唯一，`activity_versions(activity_id, version_no)` 为唯一，且外键关系与 PRD v0.2 第 5 节（含 `resources`）一致
