# class-overview Specification

## Purpose

为教师提供本班活动、家长任务与反馈的匿名汇总视图（P0 最小版），并为管理员提供同园只读视图；汇总仅包含计数、任务状态分布与反馈摘要，不包含幼儿个体信息、排名、诊断或发展评分。

## Requirements

### Requirement: 班级汇总接口权限与匿名边界
`GET /api/classes/:id/overview` SHALL 仅允许教师查看本人班级、管理员只读查看本园任何班级；未认证 MUST 返回 401 `AUTH_REQUIRED`，其他教师 MUST 返回 403 `FORBIDDEN`，班级不存在 MUST 返回 404 `CLASS_NOT_FOUND`。响应 MUST NOT 包含幼儿姓名/个体记录、排名、横向比较、诊断/能力标签、发展评分或其他班级数据。

#### Scenario: 教师查看本班汇总
- **WHEN** 教师请求本人班级的 overview
- **THEN** 返回 200 与本班汇总数据

#### Scenario: 跨班教师与未认证请求被拒绝
- **WHEN** 其他教师请求该班级 overview 或未登录用户访问
- **THEN** 分别返回 403 `FORBIDDEN` 与 401 `AUTH_REQUIRED`

### Requirement: 活动与任务计数
班级汇总 SHALL 返回 `class_id`、`activity_count`（本班全部活动数，含各状态）、`approved_activity_count`（当前状态为 `approved` 的活动数）、`parent_task_count`（本班所有活动下的家长任务总数，含过期/撤销）与 `task_status_distribution`。

#### Scenario: 计数与当前状态一致
- **WHEN** 班级内有 1 个草稿活动、1 个已确认活动和 1 个已归档活动，已确认活动下创建了 2 个家长任务
- **THEN** overview 返回 `activity_count=3`、`approved_activity_count=1`、`parent_task_count=2`

### Requirement: 任务状态分布互斥派生
`task_status_distribution` SHALL 包含 `not_viewed`、`done`、`partial`、`not_done`、`expired`、`revoked` 六个计数，且每个任务恰好归入一个桶；判定优先级 MUST 为：`revoked_at` 非空 → `revoked`；否则 `expires_at <= 当前时间` → `expired`；否则有反馈 → 对应反馈状态 `done`/`partial`/`not_done`；否则 → `not_viewed`。P0 不记录页面浏览事件，`not_viewed` 表示未过期且未提交反馈的有效任务。各桶计数之和 MUST 等于 `parent_task_count`。

#### Scenario: 任务按派生状态归类
- **WHEN** 班级存在未提交反馈且有效的任务、已完成反馈任务、部分完成反馈任务、未完成反馈任务、过期任务和已撤销任务各一个
- **THEN** 对应六个计数各为 1，且总和等于 `parent_task_count`

### Requirement: 最近反馈摘要
班级汇总 SHALL 返回 `recent_feedback` 列表，最多包含最近 10 条反馈，按 `created_at` 倒序（并列按 ID 倒序）排序；每条 MUST 包含 `activity_id`、`activity_title`、`task_id`、`status`、`feedback_text`（不超过 300 字）与 `created_at`，不得包含幼儿、家长或教师身份信息、token 或内部规则。

#### Scenario: 返回最新反馈摘要且无身份信息
- **WHEN** 本班多个任务的家长提交反馈后教师查看 overview
- **THEN** `recent_feedback` 只包含本班任务的最新反馈摘要（按时间倒序、最多 10 条），且字段不含幼儿/家长/教师身份信息或 token
