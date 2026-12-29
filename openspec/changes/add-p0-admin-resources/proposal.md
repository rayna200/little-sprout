# Proposal

## Why

当前管理端只有只读运营 API/页面，缺少一个让管理员实际“存储和管理信息资源”的后台：指南摘录、活动模板、参考资料（文本/链接）无法在系统内新建、编辑、审核、归档、检索或导入导出。同时需要保证安全规则、审计日志、已确认活动、家长反馈仍不可编辑，并明确新增资源库与 `content/` 生成内容之间的单一真源边界，避免形成两份互相漂移的数据。

## What Changes

- 新增第 10 张 SQLite 表 `resources`（P0 由 9 表增至 10 表，仍不建 `children` 表），作为**管理端资源库的唯一读写存储**；`resources` 在本次变更中**不接入生成/检索**，`content/` 仍是生成运行时的唯一真源（详见 design）。
- 新增管理员资源库 API（全部通过 `backend/app/gateway/` 鉴权/限流/统一错误处理，不新增独立中间件或异常处理器）：
  - `GET /api/admin/resources`：支持关键字搜索 `q`、按类别/年龄段/主题/状态/是否含归档筛选、分页。
  - `POST /api/admin/resources`：新建草稿（`draft`，`version=1`）。
  - `GET /api/admin/resources/{id}`：读取单个资源。
  - `PATCH /api/admin/resources/{id}`：编辑内容/元数据，`version + 1` 且状态重置为 `draft`（已审核资源修改后需重新审核）。
  - `POST /api/admin/resources/{id}/review`：`draft → reviewed`。
  - `POST /api/admin/resources/{id}/archive`：`draft/reviewed → archived`；归档后不可编辑/审核。
  - `GET /api/admin/resources/export`：导出当前组织资源 JSON（可按 `include_archived`）。
  - `POST /api/admin/resources/import`：导入导出格式 JSON，全部校验通过后批量创建为 `draft`（`version=1`），全有或全无。
  - 资源类别限定为 `guideline_excerpt`（指南摘录）、`activity_template`（活动模板）、`reference`（参考资料，文本/链接）。
- 权限与审计：所有资源库读写接口仅管理员可访问（教师调用 403 `FORBIDDEN`，未认证 401 `AUTH_REQUIRED`），按管理员所属组织隔离；管理员资源写接口经 gateway 限流（默认 60 次/60 秒，可配置，超限 429 `RATE_LIMITED`）；资源新建/编辑/审核/归档/导入写 `audit_logs`（`resource.create/update/review/archive/import`，不记录正文全文）。
- 只读边界保持：`safety_rules.yaml`、审计日志、已确认活动、家长反馈、`content/` 文件与账号仍无写接口/不可在资源库或页面编辑，只读展示。
- 前端复用现有 `frontend/` React 18 + Vite + TypeScript + Ant Design 5 工程（不新建脚手架/静态页），仅新增受管理员保护的最小页面 `/admin/resources` 并在现有 `/admin` 页增加入口；教师端/家长端页面不做改动。
- 同步更新 PRD/ADR 边界：新增 `docs/adr/0005-admin-resource-library.md`；更新 `docs/PRD-v0.2.md` M7、数据模型表清单/5.2、6.4 API、已确认决策；更新 `docs/Architecture-v0.1.md` 目录/数据表/路由/管理员能力说明；更新 `backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、`docs/Resume-Demo-v0.1.md` 相关范围说明。

**不在本变更范围：** 将 `resources` 接入生成/检索、与 `content/` 自动同步、删除/恢复归档、资源历史版本表、多租户/跨园共享、教师/家长端页面改动、真实 DeepSeek 联网验证、Docker 实测。

## Capabilities

### New Capabilities

- `admin-resources`: 管理员资源库的 SQLite 存储、CRUD/搜索筛选/分页/状态流转/版本号/归档/导入导出、管理员权限与组织隔离、网关鉴权/限流/错误处理集成、资源写操作审计与只读边界。
- `admin-resources-ui`: 现有 SPA 中的 `/admin/resources` 最小管理页与 `/admin` 入口，管理员登录后完成资源搜索/筛选/新建/编辑/审核/归档/导入导出，并保持只读边界与教师/家长端不变。

### Modified Capabilities

- `platform-core`: 修改“P0 持久化数据模型范围”要求——P0 业务表由 9 张扩展为 10 张（新增 `resources`），其余唯一约束/无 `children` 表边界不变。
- `admin-readonly`: 修改“管理员只读权限边界”要求——明确管理员仅可对独立 `resources` 资源库执行受控 CRUD；安全规则、硬阻断记录、既有活动、`content/` 生成内容、审计日志、家长反馈与账号仍不可写。

## Impact

- 新增后端：`app/models/db.py`（`Resource` 模型）、`app/schemas/resource.py`、`app/services/resource_service.py`、`app/api/admin_resources.py`；修改 `app/core/config.py`、`app/seed.py`、`app/application.py`、`app/gateway/errors.py`、`app/gateway/rate_limit.py`、`app/gateway/setup.py`、`app/gateway/deps.py`、`backend/.env.example`。
- 新增/更新测试：`backend/tests/test_admin_resources.py`；更新 `tests/test_config_platform.py`（表集合 10 张/seed）、`tests/test_frontend_hosting.py`（可选 `/admin/resources` fallback）。
- 前端：`frontend/src/api/types.ts`、`endpoints.ts`、`pages/admin/AdminResourcesPage.tsx`、`pages/admin/AdminPage.tsx`、`App.tsx`（新增路由）；不改教师/家长页面。
- 文档：`docs/adr/0005-admin-resource-library.md`、`docs/PRD-v0.2.md`、`docs/Architecture-v0.1.md`、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、`docs/Resume-Demo-v0.1.md`。
- 数据：新表 `resources`（`create_all` 自动创建；现有本地 SQLite 重启后自动补建；`seed --reset` 清理 `resources`）；不修改既有 9 表结构/业务数据；不改变 `content/` 文件。
