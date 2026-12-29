# activity-lifecycle Specification

## Purpose

管理教师选中候选项之后的完整活动生命周期：服务端重新检索与审核后保存草稿、编辑生成新版本并重审、显式确认进入 approved、归档退出，并保证审核结果绑定版本、approved 不可变、Hard Block 与 Warning 不可绕过且所有写操作可审计。

## Requirements

### Requirement: 保存草稿时服务端重新校验与审核
`POST /api/activities` SHALL 仅允许已登录教师保存候选为 `draft`；服务端 MUST 重新执行主题-年龄矩阵校验、`content/` 检索、Schema 校验、来源校验与确定性安全审核，MUST 忽略客户端回传的 `safety_review` 与 `sources` 作为信任依据。只有当审核为 `passed` 时 MUST 原子创建 `activity`、`activity_version(version_no=1)` 与绑定该版本的 `safety_review` 并返回 201；被阻断时 MUST 返回 422 `SAFETY_BLOCKED`（`details.blocked_rules`）且不写入任何记录；成功保存 MUST 写入审计日志。

#### Scenario: 保存通过审核的候选
- **WHEN** 教师提交一个通过服务端审核的候选项与本人班级 `class_id`
- **THEN** 返回 201，创建 `draft` 活动、版本 1 与对应的 `safety_review`，并写入审计日志

#### Scenario: 客户端伪造审核结果被忽略
- **WHEN** 客户端提交含危险材料的候选，并伪造 `safety_review.status=passed` 或伪造 `sources`
- **THEN** 服务端重新审核并阻断或拒绝，不创建活动或版本

#### Scenario: 被阻断候选不落库
- **WHEN** 教师提交命中 Hard Block 的候选
- **THEN** 返回 422 `SAFETY_BLOCKED` 且 `activities`、`activity_versions`、`safety_reviews` 无新增记录

### Requirement: 活动列表与详情权限
`GET /api/activities` SHALL 支持按 `class_id`、`status`、`theme` 过滤与分页；教师 MUST 只看到自己负责班级的活动，管理员可只读查看本园活动。`GET /api/activities/:id` SHALL 返回活动、当前版本内容、最新安全审核与家长任务数；教师访问非本人班级活动 MUST 返回 403 `FORBIDDEN` 且不泄露内容，活动不存在 MUST 返回 404 `ACTIVITY_NOT_FOUND`。

#### Scenario: 教师只看到本班活动
- **WHEN** 教师 A 调用 `GET /api/activities`
- **THEN** 返回列表不包含教师 B 班级的活动

#### Scenario: 详情包含版本与最新审核
- **WHEN** 教师查看自己班级的活动详情
- **THEN** 返回活动基本信息、当前版本内容、该版本最新安全审核结果与任务数

### Requirement: 草稿编辑生成新版本并重新审核
`PATCH /api/activities/:id` SHALL 仅允许教师修改本人班级的 `draft` 活动的活动内容顶层字段，MUST NOT 允许修改 `class_id`、`age_band`、`status`、`current_version_id` 或 `theme`。编辑 MUST 重新执行 Schema、来源校验与安全审核：通过时 MUST 创建 `version_no + 1` 新版本、更新当前版本并生成绑定新版本的 `safety_review`（`warnings_acknowledged=false`）；被阻断时 MUST 返回 422 `SAFETY_BLOCKED` 且不创建新版本、不改变当前版本。

#### Scenario: 合法编辑生成新版本
- **WHEN** 教师编辑 `draft` 活动内容并通过重新审核
- **THEN** 创建 `version_no=2` 的新版本并更新 `current_version_id`，新旧版本与各自审核记录均可追溯

#### Scenario: 非法编辑不产生新版本
- **WHEN** 教师把草稿步骤改出年龄门范围或加入危险材料
- **THEN** 返回 422 `SAFETY_BLOCKED`，版本号与当前版本内容保持编辑前状态

#### Scenario: 不可修改受保护字段
- **WHEN** 教师在 PATCH 请求中尝试修改 `class_id`、`age_band`、`status` 或 `current_version_id`
- **THEN** 请求被拒绝或这些字段被忽略且不发生变更

### Requirement: 审核绑定活动版本
每个活动版本 MUST 拥有独立的安全审核记录；确认操作 MUST 只使用当前最新版本的审核结果；新版本创建后 warnings 确认 MUST 重置为 `false`。旧版本的审核通过结果 MUST NOT 授权新版本被确认。

#### Scenario: 新版本重置 warning 确认
- **WHEN** 版本 1 已确认 warnings 后教师编辑产生版本 2
- **THEN** 版本 2 的审核记录 `warnings_acknowledged=false`，确认版本 2 时必须重新确认其 warnings

### Requirement: 教师确认门与 Warning 显式确认
`POST /api/activities/:id/approve` SHALL 仅允许教师确认本人班级的 `draft` 活动；最新版本必须存在 `passed` 审核结果，否则 MUST 返回 409 状态冲突且活动保持 `draft`。当最新审核包含 `warnings` 时，请求体 `warnings_acknowledged` 必须为 `true`，否则 MUST 返回 409 `WARNINGS_NOT_ACKNOWLEDGED`；显式确认后 MUST 将活动状态置为 `approved`，记录确认人与时间并写入审计日志。

#### Scenario: 未确认 warning 无法确认活动
- **WHEN** 4–5 岁“沉与浮”候选带有 `SR-W01` warning，教师未传 `warnings_acknowledged=true` 就调用确认
- **THEN** 返回 409 `WARNINGS_NOT_ACKNOWLEDGED`，活动保持 `draft`

#### Scenario: 显式确认 warning 后确认成功
- **WHEN** 教师对带 warning 的最新版本提交 `warnings_acknowledged=true`
- **THEN** 返回 200，活动状态变为 `approved`，审核记录保留 warning 与确认标记，并写入审计日志

#### Scenario: 无通过审核不能确认
- **WHEN** 活动最新版本审核为 `blocked` 或不存在通过审核
- **THEN** 确认失败并返回 409，状态保持 `draft`

### Requirement: 已确认活动不可变
已处于 `approved` 状态的活动 MUST NOT 被 `PATCH` 修改；尝试修改 MUST 返回 409 `ACTIVITY_IMMUTABLE` 且版本与状态保持不变。P0 中修改已确认活动 MUST 通过新建活动完成。

#### Scenario: 修改已确认活动被拒绝
- **WHEN** 教师对 `approved` 活动调用 `PATCH /api/activities/:id`
- **THEN** 返回 409 `ACTIVITY_IMMUTABLE`，活动版本与状态不变

### Requirement: 活动归档
`POST /api/activities/:id/archive` SHALL 允许教师将本人班级的 `draft` 或 `approved` 活动置为 `archived` 并写入审计日志；`archived` 活动 MUST NOT 再被编辑或确认，历史版本与审核记录 MUST 仍可只读查看。

#### Scenario: 归档已确认活动
- **WHEN** 教师归档一个 `approved` 活动
- **THEN** 状态变为 `archived`，写入审计日志，随后 PATCH 或 approve 该活动均失败

#### Scenario: 归档草稿
- **WHEN** 教师归档一个 `draft` 活动
- **THEN** 状态变为 `archived`，该活动不再可编辑或确认

### Requirement: 活动写操作审计与匿名边界
活动保存、编辑、确认、归档与安全阻断事件 MUST 写入 `audit_logs`，记录操作者、动作、资源类型/ID 与不含密钥/明文 token/完整 prompt 的摘要；活动相关数据模型与响应 MUST NOT 包含幼儿姓名、幼儿账号或诊断/排名字段。

#### Scenario: 活动状态变更可审计
- **WHEN** 教师完成保存、编辑、确认或归档操作
- **THEN** 每次操作均可在 `audit_logs` 中查到对应的操作者、动作与资源 ID
