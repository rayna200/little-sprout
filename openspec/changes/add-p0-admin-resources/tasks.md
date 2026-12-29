# Tasks

## 1. 边界、配置与网关扩展

- [x] 1.1 新增 `docs/adr/0005-admin-resource-library.md`（记录 `resources` 与 `content/` 单一真源边界、受控管理员资源库 CRUD、只读保护范围、不接入生成），同步更新 `docs/PRD-v0.2.md`（M7、§5.2 增加 `resources` 表/10 表清单、§6.4 资源 API、§13 决策、§14 单一真源/只读边界）、`docs/Architecture-v0.1.md`（目录/数据表 10/API 路由/前端 `/admin/resources`/测试矩阵/网关限流归属）；验证：文档边界一致且无“9 表/管理端不做任何内容 CRUD”旧表述残留
- [x] 1.2 在 `Settings` 增加 `admin_resource_rate_limit_requests`（默认 60）与 `admin_resource_rate_limit_window_seconds`（默认 60）与正整数校验，更新 `.env.example`；在 `gateway/errors.py` 增加 `RESOURCE_NOT_FOUND`(404)、`RESOURCE_IMMUTABLE`(409) 错误码映射；验证：配置与错误映射单测通过（沿用 gateway 错误结构）
- [x] 1.3 在 `gateway/rate_limit.py` 新增 `AdminWriteRateLimiter`，`gateway/setup.py` 初始化 `app.state.admin_resource_rate_limiter`，`gateway/deps.py` 增加 `admin_write_rate_limit` 依赖（require_admin + 按管理员限流，超限 429）；验证：低阈值配置下写接口限流测试通过，鉴权/错误仍由 gateway 统一处理

## 2. 数据库与资源服务

- [x] 2.1 在 `app/models/db.py` 新增 `Resource` 模型（`resources` 表、字段/约束/CHECK/索引按 design；`org_id` 外键、`created_by/updated_by` 外键），更新 `app/seed.py` `_clear_all` 清理 `Resource`，更新 `tests/test_config_platform.py` 表集合/数量断言为 10 表（含 `resources`）并补 seed reset 清理资源断言；验证：相关数据库/seed 测试通过
- [x] 2.2 新增 `app/schemas/resource.py`（创建/更新/响应/列表/导入导出 schema 与字段校验：category 枚举、title/body/url/tags/source_note 限制、类别 body/url 规则、extra=forbid）与 `app/services/resource_service.py`（搜索/筛选/分页、详情、创建 draft v1、PATCH 版本+1 重置 draft、review/archive 状态机、export/import 全量校验事务、组织隔离、`RESOURCE_NOT_FOUND`/`RESOURCE_IMMUTABLE` 错误、`resource.*` 审计且元数据不含正文）；验证：服务层单测/接口测试覆盖状态流转、版本、搜索筛选、导入导出与审计
- [x] 2.3 新增 `app/api/admin_resources.py`（8 个端点顺序正确：export/import 在 `{resource_id}` 前；读 `require_admin`、写 `admin_write_rate_limit`；全部使用 `gateway` 错误/依赖）并在 `application.py` 注册 `/api` 路由；验证：权限/路由/错误 envelope/request_id 测试通过

## 3. 后端自动化测试

- [x] 3.1 新增 `tests/test_admin_resources.py` 覆盖：未认证 401/教师 403/管理员 200、跨组织 404；创建/字段校验/非法类别；搜索、类别/年龄/主题/状态/归档筛选、分页排序、默认排除归档；详情；review/edit/version+1/draft 重置/archive/409 不可变；export/import 往返、非法全有或全无、≤100 项；audit_logs 写入与敏感正文不落审计、读操作不写审计；低阈值网关写限流 429；错误码 404/409/envelope；资源 API 不改 `content/`、活动、家长反馈且 mock 生成不受影响；验证：新增测试全部通过
- [x] 3.2 运行完整 `backend` pytest（既有 154 + 新增用例，含更新后的表数断言）并记录通过数；验证：`pytest -q` 全绿，原有活动/家长/评测/静态托管理行为不变

## 4. 前端管理员最小页面

- [x] 4.1 在 `frontend/src/api/types.ts`、`endpoints.ts` 增加资源库类型与 8 个 API 客户端调用（复用 `apiRequest` 的 JWT/统一错误/401 跳转）；验证：TypeScript 编译通过
- [x] 4.2 新增 `frontend/src/pages/admin/AdminResourcesPage.tsx`（搜索/类别/年龄段/主题/状态/含归档筛选与分页表格；新建/编辑 Modal 表单与校验；按状态显示审核/归档操作；导出 JSON 下载；导入文件/粘贴 JSON；只读边界提示；默认转义无 `dangerouslySetInnerHTML`）；在 `App.tsx` 增加 `/admin/resources` 管理员路由，在 `AdminPage.tsx` 增加资源库入口按钮且保留原有只读运营区块；不改教师端/家长端页面；验证：`npm run build`（tsc --noEmit && vite build）成功
- [x] 4.3 更新 `backend/tests/test_frontend_hosting.py`（或冒烟）验证 `/admin/resources` SPA fallback；启动本地 uvicorn 冒烟管理员登录 → `/admin` → `/admin/resources` 页面与资源 CRUD API；验证：页面路由返回 index、管理员 CRUD/导出导入 API 冒烟通过

## 5. 文档收尾与归档

- [x] 5.1 更新 `backend/README.md`（10 表含 `resources`、资源库 API/页面、管理端限流配置、`/admin/resources` 入口）、`backend/tests/ACCEPTANCE_MAP.md`（资源库/前端/网关测试映射与测试数、只读边界说明）、`docs/Resume-Demo-v0.1.md`（最终测试数/规格数/管理端资源库范围与未验证边界）；验证：文档与实际实现/命令一致
- [x] 5.2 检查 `git diff`（业务改动仅限资源库/前端管理员页/网关扩展/测试/文档），确认 `content/`、教师端、家长端与既有只读 API 未被改动；验证：diff 审阅通过
- [x] 5.3 运行最终全量 `pytest -q` 与前端 `npm run build`，更新 OpenSpec tasks 状态，提交实现与文档同一次提交，并按 OpenSpec archive 流程归档 `add-p0-admin-resources`（同步 `admin-resources`/`admin-resources-ui`/`platform-core`/`admin-readonly` specs）；验证：工作区干净、`openspec validate --specs` 通过、无活跃变更

## Workflow follow-up

- 实现、验证与评审完成后，按 OpenSpec archive 流程归档 `add-p0-admin-resources` 并同步 2 个新 capability + 2 个 MODIFIED capability 的主 specs；如 `admin-readonly` main spec 的 Purpose 仍为旧措辞，一并更新为主 spec 新 Purpose。
- 归档后如计划把 `resources` 接入生成检索，需另立 ADR/变更明确唯一真源迁移策略，不在本变更中自动同步。
