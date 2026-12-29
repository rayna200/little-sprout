# web-frontend Specification

## Purpose

提供 LittleSprout P0 的三端单页应用：教师登录并完成活动生成/编辑/审核/确认/归档与匿名家长任务管理，家长通过匿名链接查看任务并反馈，管理员只读查看运营与评测数据；所有文本默认转义，遵循匿名与安全边界。

## Requirements

### Requirement: SPA 路由与角色访问控制
前端 SHALL 提供路由 `/login`、`/teacher/activities`、`/teacher/activities/:id`、`/teacher/classes/:id`、`/p/:token`、`/admin`；教师路由要求已登录教师，管理员页要求已登录管理员，未登录/角色不符时重定向或显示无权限提示；`/p/:token` 无需登录且不显示教师/管理员导航；前端权限控制仅用于展示，所有数据权限仍依赖服务端校验。会话 JWT 仅存于浏览器 localStorage（键区分），登出/401 时清除。

#### Scenario: 教师登录后进入工作台
- **WHEN** 教师使用演示账号登录成功
- **THEN** 跳转到 `/teacher/activities` 并加载本班班级与活动列表

#### Scenario: 未登录或角色不符访问受保护路由
- **WHEN** 未登录访问 `/teacher/activities` 或管理员访问 `/teacher/*`、教师访问 `/admin`
- **THEN** 分别跳转到 `/login` 或显示无权限提示，不展示受限业务数据

### Requirement: 教师活动生成与保存
教师端 SHALL 提供按班级（年龄段来自班级）、主题（按当前班级年龄段提供 P0 可选主题）、材料、可选时长与备注生成 3 个候选活动的表单，显示 loading 与统一错误（含 `SAFETY_BLOCKED` 命中规则列表）；每个候选展示标题、材料、步骤、安全提示、观察指标、家庭延伸、来源以及 `safety_review`（状态/warnings/blocked_rules/engine_version）；仅 `passed` 候选可保存为草稿，`blocked` 候选不可保存且展示阻断原因；界面显示“AI 辅助生成，需教师审核；演示内容待教研复核”。

#### Scenario: 生成并保存通过的候选
- **WHEN** 教师选择中班、主题“沉与浮”、材料并提交生成
- **THEN** 页面展示 3 个候选及安全检查结果，点击通过候选的“保存为草稿”成功并跳转或提示活动已创建

#### Scenario: 生成失败或越权错误展示
- **WHEN** 生成接口返回 `THEME_AGE_NOT_SUPPORTED`、`RATE_LIMITED`、`SAFETY_BLOCKED` 或 `LLM_*` 错误
- **THEN** 页面用统一错误提示展示 `error.message` 与 `request_id`，不崩溃且不清空表单

### Requirement: 教师活动详情编辑、确认与归档
活动详情页 SHALL 展示活动状态、当前版本内容、最新安全审核结果与来源；`draft` 状态可编辑允许字段（标题、领域、时长、材料、步骤、安全提示、观察指标、家庭延伸）并保存（PATCH），保存后展示新版本或阻断原因；`draft` 且有 warnings 时确认前必须勾选/显式确认 warnings，未确认时展示服务端 `WARNINGS_NOT_ACKNOWLEDGED`；`approved` 活动禁用编辑并允许归档；`archived` 仅只读展示；已确认活动不可编辑的提示明确。

#### Scenario: 编辑草稿并确认
- **WHEN** 教师修改草稿标题/步骤并保存，随后勾选确认 warnings 并点击确认
- **THEN** 页面显示版本更新与审核结果，确认成功后状态变为 `approved` 且编辑控件禁用

#### Scenario: 修改被安全规则阻断
- **WHEN** 教师在编辑表单加入危险材料并保存
- **THEN** 页面展示 422 `SAFETY_BLOCKED` 的服务端原因与命中规则，版本保持不变

### Requirement: 教师匿名家长任务与班级汇总
活动详情页 SHALL 对 `approved` 活动提供“生成家长任务”操作，成功后展示并允许复制仅返回一次的 `/p/:token` 链接；列出活动任务（派生状态、过期时间、撤销时间、反馈摘要）并允许撤销任务（刷新状态）；`/teacher/classes/:id` SHALL 展示班级 overview：活动/确认/任务计数、六项任务状态分布、最近反馈列表，不含排名、横向比较、幼儿个体信息；页面提示反馈仅本班教师可见且不填写儿童个人信息。

#### Scenario: 创建并复制家长链接
- **WHEN** 教师对已确认活动点击生成家长任务
- **THEN** 页面展示 `/p/{token}` 链接与过期时间，可复制，任务列表新增该任务且不展示 token 哈希

#### Scenario: 查看班级匿名汇总
- **WHEN** 教师打开本班汇总页
- **THEN** 显示计数、任务状态分布与最近反馈摘要，页面无排名/幼儿信息字段

### Requirement: 家长匿名任务页
`/p/:token` SHALL 采用移动优先响应式布局，无需登录即可加载任务快照并展示标题、年龄段、家庭延伸任务、材料、安全提醒与当前反馈状态；提供反馈表单：状态 `done/partial/not_done` 单选、可选反馈文本（≤300 字，显示字数计数）、“请勿填写孩子姓名等个人信息”提示；提交后展示成功与最新反馈；无效/过期/撤销统一返回 404 `TASK_NOT_FOUND` 时展示“任务不存在或已失效”的友好页面且不泄露状态；页面不显示教师/管理员导航、班级/组织/幼儿信息、其他任务链接。所有文本按纯文本渲染（不解析 HTML），不使用 `dangerouslySetInnerHTML`。

#### Scenario: 家长查看任务并提交反馈
- **WHEN** 家长用有效 token 打开页面并选择“已完成”、填写简短反馈后提交
- **THEN** 页面展示任务信息与提交成功后的最新反馈

#### Scenario: 过期/无效 token 提示
- **WHEN** 家长打开过期、撤销或随机 token 的 `/p/:token` 页面
- **THEN** 页面展示统一的“任务不存在或已失效”提示，不展示任务内容

### Requirement: 管理员只读运营页
`/admin` SHALL 仅管理员可访问，展示：本园关键计数与最近安全阻断；审计日志列表（支持 action/resource_type 过滤与分页）；安全规则摘要（版本、Hard Block/Warning/内容红线、年龄门阈值）；内容来源列表（模板/指南来源元数据）；评测报告列表（最近报告的 layer/status/summary/cases 概要）；页面 MUST 不提供任何修改安全规则、活动、账号或内容的写操作控件，所有展示文本默认转义。

#### Scenario: 管理员查看只读运营数据
- **WHEN** 管理员登录后打开 `/admin`
- **THEN** 页面加载计数、最近阻断、审计、规则、来源与评测报告，且无编辑/删除/保存按钮

### Requirement: 前端安全渲染与演示声明
前端所有页面 MUST 使用 React 默认转义展示服务端文本，不使用 `dangerouslySetInnerHTML` 或 `innerHTML`；不在日志/控制台打印密码、JWT 或家长 token；教师端/登录页显示演示声明与“内容待教研复核”提示；关键操作按钮有明确中文文案且不只依赖颜色表达状态。

#### Scenario: 恶意文本不执行
- **WHEN** 服务端返回包含 `<script>` 或 HTML 的标题/反馈文本
- **THEN** 页面将其作为纯文本显示，不执行脚本
