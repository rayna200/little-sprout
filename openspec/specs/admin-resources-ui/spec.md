# admin-resources-ui Specification

## Purpose

在现有 React 18 + Vite + TypeScript + Ant Design 5 前端工程中，仅扩展管理员侧最小页面：在 `/admin` 增加资源库入口并新增受管理员保护的 `/admin/resources` 页面完成资源搜索、筛选、新建、编辑、审核、归档与导入导出；教师端/家长端不做改动，受保护数据保持只读展示。

## Requirements

### Requirement: `/admin/resources` 路由与管理员访问控制
前端 SHALL 在现有 `frontend/` SPA 中新增 `/admin/resources` 路由，复用现有登录会话与管理员路由守卫：未登录跳转 `/login`，教师访问展示无权限提示，管理员可进入；现有 `/admin` 只读运营页 MUST 增加通往资源库的入口（按钮/链接），其原有只读运营区块与只读边界保持不变；教师端与家长端页面 MUST NOT 在本变更中被修改。

#### Scenario: 管理员从运营页进入资源库
- **WHEN** 管理员登录后打开 `/admin` 并点击资源库入口
- **THEN** 跳转到 `/admin/resources` 并加载本组织资源列表

#### Scenario: 教师或未登录访问资源库被阻止
- **WHEN** 教师或未登录用户访问 `/admin/resources`
- **THEN** 分别显示无权限提示或跳转 `/login`，不调用管理员资源写接口

### Requirement: 资源库列表、搜索筛选与 CRUD 交互
`/admin/resources` SHALL 提供：搜索框（关键字）、类别/年龄段/主题/状态/是否包含归档筛选、分页资源表格（标题/类别/状态/版本/年龄段/主题/更新时间/操作）；新建/编辑表单（category、title、summary、body、url、age_band、theme、tags、source_note，字段级校验与统一错误展示）；操作按钮按状态显示——`draft` 可编辑/审核/归档，`reviewed` 可编辑（将重置草稿）/归档，`archived` 只读；导出按钮下载 JSON，导入支持选择 JSON 文件或粘贴 JSON 并展示成功/失败结果；所有服务端文本按 React 默认转义，不使用 `dangerouslySetInnerHTML`。

#### Scenario: 管理员完成创建-编辑-审核-归档流程
- **WHEN** 管理员在 `/admin/resources` 新建草稿、编辑保存、点击审核、再点击归档
- **THEN** 表格中该资源状态与版本号按服务端响应更新，最终为 `archived` 且只读

#### Scenario: 搜索筛选与导入导出反馈
- **WHEN** 管理员输入关键字/类别筛选，或点击导出/导入 JSON
- **THEN** 列表按筛选条件刷新；导出得到 JSON 文件；导入成功后列表刷新并提示导入数量，失败时展示服务端错误信息（含 request_id）

### Requirement: 只读边界展示与统一错误处理
`/admin` 与 `/admin/resources` SHALL 明确提示受保护只读范围（`safety_rules.yaml`、审计日志、已确认活动、家长反馈仅只读展示，不可编辑）；资源页面 MUST NOT 为这些数据提供编辑/删除控件，仅调用 `/api/admin/resources*` 管理员接口；前端统一通过现有 API 客户端附加 JWT、解析统一错误格式与 `request_id`，401 清除会话回登录；不修改教师端/家长端业务行为。

#### Scenario: 只读提示与无写控件
- **WHEN** 管理员查看 `/admin` 与 `/admin/resources`
- **THEN** 页面显示只读范围提示，安全规则/审计/已确认活动/家长反馈区域没有编辑或删除按钮

#### Scenario: 资源接口错误统一展示
- **WHEN** 资源创建/编辑/导入返回 400/403/404/409/429 统一错误
- **THEN** 页面展示 `error.message`、`error.code` 与 `request_id`，不崩溃且不清空未提交表单
