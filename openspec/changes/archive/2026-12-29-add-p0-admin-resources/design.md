# Design

## Context

现有管理端只有只读运营 API（overview/audit-logs/safety-rules/content-sources/eval-runs）与现有 `/admin` 只读页；显式网关层 `backend/app/gateway/` 已落地（`errors.py`/`logging.py`/`middleware.py`/`handlers.py`/`deps.py`/`rate_limit.py`/`setup.py`），统一承载鉴权、限流、错误格式、异常处理与日志。前端已有 `frontend/` React 18 + Vite + TypeScript + Ant Design 5 + React Router 6 工程（三端页面 + FastAPI 同源静态托管）。本变更新增独立的管理端资源库（SQLite `resources` 表 + API + `/admin/resources` 页面），同时不破坏既有只读边界与生成链路。

## 两个明确回答

### 1. `resources` 与 `content/` 谁是运行时真源？

- **生成/检索/安全规则的运行时真源仍是 `content/`**：`app/services/content.py` 只读加载根目录 `content/` 的 `safety_rules.yaml`、模板 YAML、指南 Markdown；`/activities/generate` 的 grounding 检索、来源校验、确定性安全审核只依赖该内容包，本变更不修改这条链路。
- **SQLite `resources` 表是新管理端资源库的唯一真源**：资源的增删改查/审核/归档/导入导出只读写 `resources` 表（与 `audit_logs`），不写入也不读取 `content/` 文件。
- **本次不做任何自动复制/同步/双写**：不会把 `content/` 的 12 模板/5 指南导入 `resources`，也不会让 `resources` 覆盖 `content/`；因此同一份数据不存在“两份真源”。`resources` 先只做管理端存储，**不接入生成检索**。
- 后续若要让资源库内容进入生成，需要另立 ADR/变更并明确迁移策略与唯一真源（例如由 `resources` 接管或生成导入发布到 `content/`），不能在本变更里做成双向同步。

### 2. 前端是新建 `frontend/` 脚手架还是静态页？

- **复用现有 `frontend/` 脚手架**（React 18 + Vite + TypeScript + Ant Design 5 + React Router 6），不新建第二套工程、不做纯静态页。
- 本变更前端只改管理员侧：新增受 `RequireAuth role="admin"` 保护的 `/admin/resources` 路由页面，并在现有 `/admin` 页增加“资源库管理”入口；现有 `/admin` 只读运营区块保留。
- **教师端、家长端页面不做改动**；`/admin/resources` 的 SPA history fallback 复用已实现的 FastAPI 静态托管，无需新增中间件/路由重写。

## Goals / Non-Goals

**Goals:**

- 新增第 10 张表 `resources`（`create_all` 自动创建）；种子 reset 清空资源；不建 `children` 表、不改既有 9 表结构。
- 资源库 CRUD：三类资源（指南摘录、活动模板、参考资料文本/链接）、搜索、按类别/年龄/主题/状态筛选、分页、新建、编辑（版本号递增并重置草稿）、审核（draft→reviewed）、归档、导入导出、组织隔离。
- 所有新 API 的鉴权、限流、错误处理统一走 `backend/app/gateway/`（不新增独立中间件/异常处理器；新错误码映射和写限流器归属 gateway）。
- 资源写操作写 `audit_logs`；受保护数据只读不变（`safety_rules.yaml`、审计日志、已确认活动、家长反馈、`content/`、账号）。
- 前端仅管理员 `/admin` 入口 + `/admin/resources` 最小管理页，能登录、看运营数据、对资源 CRUD/导入导出。
- 同步更新 PRD/ADR 边界与文档。

**Non-Goals:**

- 不将 `resources` 接入生成检索/模板矩阵/安全规则；不做 `content/` 与 `resources` 同步/双写/迁移。
- 不新增删除（硬删除）或取消归档/恢复接口（归档即删除语义；P0 不物理删）；不引入资源历史版本表（版本号 + audit_logs 足够）。
- 不改教师端/家长端页面与 API；不改活动/家长/评测业务逻辑；不改既有只读管理端响应契约。
- 不做资源富文本/Markdown 渲染/文件上传/图片附件；正文按纯文本/字符串保存，前端默认转义。

## Decisions

### 1. 数据模型：`resources`（第 10 张 P0 业务表）

SQLAlchemy 模型 `Resource`（`backend/app/models/db.py`）：

| 字段 | 类型/约束 | 说明 |
|---|---|---|
| `id` | TEXT PK，`res_...` | 新建资源 ID；唯一 |
| `org_id` | TEXT FK `organizations.id` NOT NULL | 组织隔离（管理员仅本园） |
| `category` | TEXT NOT NULL CHECK in (`guideline_excerpt`,`activity_template`,`reference`) | 指南摘录/活动模板/参考资料 |
| `title` | TEXT NOT NULL | 1–200 字 |
| `summary` | TEXT NULL | ≤500 字 |
| `body` | TEXT NULL | ≤5000 字；guide/template 必填，reference 与 url 至少一项 |
| `url` | TEXT NULL | 可选；须 http/https，≤500 字（主要给参考资料链接/模板来源） |
| `age_band` | TEXT NULL CHECK in (`3-4`,`4-5`,`5-6`)（NULL 允许） | 筛选维度 |
| `theme` | TEXT NULL | ≤50 字，筛选维度 |
| `tags_json` | TEXT NOT NULL 默认 `"[]"` | JSON 字符串数组，≤20 项、每项 ≤30 字 |
| `source_note` | TEXT NULL | ≤500 字（来源/版权/待复核说明） |
| `status` | TEXT NOT NULL CHECK in (`draft`,`reviewed`,`archived`)，默认 `draft` | 状态机 |
| `version` | INTEGER NOT NULL 默认 1，CHECK ≥1 | 每次成功 PATCH 递增 1；创建/审核/归档/导入不变 |
| `created_by` / `updated_by` | TEXT FK `users.id` NOT NULL | 管理员用户 ID |
| `created_at` / `updated_at` | TEXT NOT NULL（ISO UTC） | 时间戳 |
| `archived_at` | TEXT NULL | 归档时间；非空即 archived |

- 建表通过 `Base.metadata.create_all` 自动补建（现有本地库重启自动增加 `resources`，无需 Alembic）；`app/seed.py` 的 `_clear_all` 增加 `Resource`，`seed --reset` 一并清理资源。
- 资源不存幼儿个人信息；不建 `children`；不修改既有 9 表。

### 2. 状态机、版本号与校验规则

- 创建：客户端只允许提交内容/元数据字段（title/category/summary/body/url/age_band/theme/tags/source_note）；服务端强制 `status=draft`、`version=1`、`org_id=admin.org_id`、`created_by=updated_by=admin.id`、`archived_at=null`；返回 201。
- 字段校验（Pydantic `ResourceCreate`/`ResourceUpdate`，统一在 service/schema 层，错误由 gateway handler 转 400 `INVALID_INPUT`）：
  - `category` 仅三个枚举；`title` 1–200；`summary` ≤500；`body` ≤5000；`url` 若提供须 `http://` 或 `https://` 且 ≤500；`age_band` 若提供枚举；`theme` ≤50；`tags` list ≤20 项、每项 ≤30 非空；`source_note` ≤500。
  - `guideline_excerpt`/`activity_template` 必须 `body` 非空；`reference` 必须 `body` 或 `url` 至少一个非空；否则 400 `INVALID_INPUT`。
- 编辑（PATCH）：仅允许更新内容/元数据字段；使用 `model_fields_set` 区分“未提供（保持）”与“显式 null（清空可空字段）”；空更新（无字段）→ 400 `INVALID_INPUT`；合并后重新做完整校验。成功时 `version += 1`、`status="draft"`（即使原为 reviewed，必须重新 review）、`updated_by/updated_at` 更新；写 `resource.update` 审计。
- 审核（review）：仅 `draft → reviewed`；`reviewed`/`archived` → 409 `RESOURCE_IMMUTABLE`；版本号不变；写 `resource.review` 审计。
- 归档（archive）：`draft`/`reviewed → archived`，设置 `archived_at`；已 `archived` → 409 `RESOURCE_IMMUTABLE`；写 `resource.archive` 审计。归档不可编辑/审核；不提供取消归档/硬删除。
- 跨组织资源 ID 统一 404 `RESOURCE_NOT_FOUND`（不泄露是否存在）；读取不存在同码。

### 3. API 契约（全部路径前缀 `/api`）

| 方法 | 路径 | 权限/限流 | 说明 |
|---|---|---|---|
| GET | `/admin/resources` | admin | 搜索/筛选/分页列表；读不审计 |
| POST | `/admin/resources` | admin + gateway 写限流 | 新建 draft v1；201；`resource.create` 审计 |
| GET | `/admin/resources/export` | admin | 导出 JSON（默认非归档，`include_archived=true` 含归档） |
| POST | `/admin/resources/import` | admin + gateway 写限流 | 导入 JSON 批次（≤100），全量校验后事务创建 draft v1；`resource.import` 审计 |
| GET | `/admin/resources/{id}` | admin | 单资源详情；404 `RESOURCE_NOT_FOUND` |
| PATCH | `/admin/resources/{id}` | admin + gateway 写限流 | 编辑 → version+1、status=draft；`resource.update` 审计 |
| POST | `/admin/resources/{id}/review` | admin + gateway 写限流 | draft→reviewed；`resource.review` 审计 |
| POST | `/admin/resources/{id}/archive` | admin + gateway 写限流 | draft/reviewed→archived；`resource.archive` 审计 |

- 路由顺序：`/export`、`/import` 必须在 `/{id}` 之前注册；资源 router 在 `router` 内定义顺序或独立注册避免被 `{resource_id}` 捕获。
- 列表查询参数：`q`（在 title/summary/body/tags 中不区分大小写子串搜索，SQL LIKE 转义 `%/_`/`\\`）、`category`、`age_band`、`theme`、`status`、`include_archived`（bool，默认 false）、`page`≥1（默认1）、`page_size` 1–100（默认20）；默认排除 `archived`，当 `status=archived` 或 `include_archived=true` 时包含归档；排序 `updated_at DESC, id DESC`；响应 `{items:[ResourceOut], page, page_size, total}`。
- `ResourceOut` 字段：`id, org_id, category, title, summary, body, url, age_band, theme, tags, source_note, status, version, created_by, updated_by, created_at, updated_at, archived_at`。
- 导出格式：`{format_version:1, exported_at, resources:[{category,title,summary,body,url,age_band,theme,tags,source_note,status,version,archived_at?}]}`（默认非归档；`include_archived=true` 包含 `archived_at`；不导出 `id/org_id/created_by/updated_by/created_at/updated_at` 以利于跨环境导入）。
- 导入请求：`{format_version:1, resources:[...]}`（无 `format_version` 或≠1 → 400 `INVALID_INPUT`）；最多 100 项；每项按创建规则校验；忽略任何 `id/status/version/archived_at` 并强制新 `res_` / `draft` / `version=1`；先全量校验再在一个事务内创建，任一失败 400 且零写入；响应 `{imported: n, resource_ids: [...]}`。
- 审计元数据：单资源操作 `{"category", "version", "status"?, "action"}` 级别摘要（`resource_id` 写到 `audit_logs.resource_id`），不含 `body/url/summary` 全文；导入 `{"imported": n}`；`resource_type="resource"`、`actor_id=admin.id`、`org_id=admin.org_id`。读操作/导出不写审计。

### 4. 网关集成（统一经过 `backend/app/gateway/`）

- 新路由 `app/api/admin_resources.py`：
  - 鉴权：读接口 `Depends(require_admin)`；写接口 `Depends(admin_write_rate_limit)`（内部先 `require_admin` 再限流，返回当前管理员）；全部来自 `app.gateway.deps`，禁止新增旁路鉴权。
  - 错误：抛 `app.gateway.errors.AppError`；在 `gateway/errors.py` 的 `ERROR_STATUS_CODES` 新增 `RESOURCE_NOT_FOUND: 404`、`RESOURCE_IMMUTABLE: 409`；异常统一由 `gateway.handlers` 现有处理器输出 envelope + `request_id`；不新增 exception handler/middleware。
  - 限流：在 `gateway/rate_limit.py` 新增 `AdminWriteRateLimiter`（滑动窗口/线程锁，与现有 limiter 风格一致）；`gateway/setup.py` 用配置初始化 `app.state.admin_resource_rate_limiter`；`gateway/deps.py` 增加 `admin_write_rate_limit(request, user=Depends(require_admin)) -> User`（按 `user.id` 计数，超限抛 429 `RATE_LIMITED`）。配置新增 `admin_resource_rate_limit_requests`（默认 60）、`admin_resource_rate_limit_window_seconds`（默认 60），环境变量 `ADMIN_RESOURCE_RATE_LIMIT_REQUESTS`/`ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS`，校验正整数，写 `.env.example`。
  - 中间件/日志/request_id/统一错误自动适用（gateway 已注册）；资源接口无需额外 middleware。
- 权限/组织隔离：`require_admin` 保证教师 403、未认证 401；所有查询/写入带 `org_id == user.org_id` 条件；跨组织返回 404 `RESOURCE_NOT_FOUND`。
- 只读边界：不改既有 `/api/admin/*` 只读端点；不新增安全规则/审计/活动/反馈/账号写路由；资源 schema 的 `category` 枚举拒绝其他类型；`content/` 文件不被任何资源 API 读写。
- `application.py` 仅增加 `app.include_router(admin_resources.router, prefix="/api")`；不新增中间件/异常处理器。

### 5. 资源库只读边界与既有能力关系

- 保留：`GET /api/admin/overview|audit-logs|safety-rules|content-sources|eval-runs` 全部只读不变；`GET /admin` 原有只读运营页区块保持不变，只增加资源库入口。
- 不可编辑：`content/safety_rules.yaml`、`content/` 文件、`audit_logs`、已确认/归档活动、家长反馈、用户/班级账号；资源 API 无对应写入口；`category` 仅 3 类；任何 `PATCH/POST /api/admin/safety-rules` 等继续 405/404。
- PRD/ADR 边界：新增 `docs/adr/0005-admin-resource-library.md`（状态 Accepted，记录 `resources` 与 `content/` 单一真源边界、受控管理员资源 CRUD 例外、不接入生成、只读保护范围）；更新 `docs/PRD-v0.2.md`：
  - M7：从“仅最小只读运营页、不做内容 CRUD”调整为“只读运营页 + 受控管理员资源库（指南摘录/活动模板/参考资料，独立 `resources` 表，不接入生成检索，不改 `content/`）”；明确 `safety_rules.yaml`/审计/已确认活动/家长反馈仍不可编辑。
  - §5.2：新增 `resources` 表字段表，关系概览注明独立表、不与现有业务表外键耦合（仅 `org_id`/用户审计字段），P0 表清单 9→10。
  - §6.4：补充 `/admin/resources` 8 个端点（读写权限 admin；写限流/审计/错误码说明）；§14 可补充“单一真源：`content/` 为生成运行时唯一真源，`resources` 为管理端资源库唯一真源，不双向同步”。
  - §13 已确认决策第 3 条同步更新管理端范围。
- `docs/Architecture-v0.1.md`：目录树增加 `models/Resource`、`schemas/resource.py`、`services/resource_service.py`、`api/admin_resources.py`、`pages/admin/AdminResourcesPage.tsx`；§8 P0 表 9→10 并列出 `resources`；§9 API 增加资源端点；§10 路由增加 `/admin/resources`；§11 测试矩阵增加 `test_admin_resources.py`；网关层章节注明 admin write 限流依赖归属 `gateway/deps.py`/`gateway/rate_limit.py`/`gateway/setup.py`。
- `backend/README.md`/`backend/tests/ACCEPTANCE_MAP.md`/`docs/Resume-Demo-v0.1.md`：更新表数、管理端资源库 API/页面、测试数、未变更的边界说明。

### 6. 前端（复用现有 `frontend/`）

- `frontend/src/api/types.ts`：新增 `ResourceCategory`/`ResourceStatus`/`ResourceItem`/`ResourceListResponse`/`ResourceCreatePayload`/`ResourceUpdatePayload`/`ResourceExportPayload`/`ResourceImportResponse`。
- `frontend/src/api/endpoints.ts`：新增 `listAdminResources(params)`、`getAdminResource(id)`、`createAdminResource(body)`、`updateAdminResource(id, body)`、`reviewAdminResource(id)`、`archiveAdminResource(id)`、`exportAdminResources(includeArchived?)`、`importAdminResources(payload)`；全部走现有 `apiRequest`（JWT、统一错误、401 清会话）。
- `frontend/src/pages/admin/AdminResourcesPage.tsx`：
  - 顶部返回 `/admin`、标题“资源库管理”、只读边界提示（安全规则/审计/已确认活动/家长反馈仅只读展示，不可编辑；本资源库不接入生成检索）。
  - 筛选区：搜索输入 `q`、类别 Select、年龄段 Select、主题输入、状态 Select（含归档）、是否包含归档 Checkbox、查询/重置；表格列：标题/类别/状态 Tag/版本/年龄段/主题/更新时间/操作（查看编辑 / 审核 / 归档），分页；操作按状态可用性控制。
  - 新建/编辑 Modal + Form：category、title、summary、body（TextArea）、url、age_band、theme、tags（逗号分隔转数组）、source_note；提交调用 create/update，错误用 `formatApiError` 展示（含 request_id）；编辑 reviewed 提示保存后将重置为 draft 且版本 +1。
  - 导出按钮调用 `exportAdminResources` 得到 JSON 后通过 Blob + `URL.createObjectURL` 下载 `resources-export.json`；导入支持文件选择（读取文本 JSON.parse 后提交）或粘贴 JSON 到 TextArea 提交；成功后提示导入数量并刷新列表。
  - 全部文本 React 默认转义，禁止 `dangerouslySetInnerHTML`。
- `frontend/src/pages/admin/AdminPage.tsx`：在页头/顶部添加“资源库管理”按钮跳转 `/admin/resources`；其余只读内容不变。
- `frontend/src/App.tsx`：新增 `/admin/resources` 路由包裹 `RequireAuth role="admin"`。
- 不改 `pages/teacher/*`、`pages/parent/*`；`npm run build`（tsc --noEmit && vite build）通过。

### 7. 测试策略

- 后端新增 `tests/test_admin_resources.py`：
  - 权限/组织：未认证 401、教师 403（读/写）、管理员 200；org B 管理员不能读/改 org A 资源（404 `RESOURCE_NOT_FOUND`）。
  - CRUD/校验：三类资源创建成功（草稿 v1）、非法 category/缺 body/url/非法 URL/超长/空更新 400 `INVALID_INPUT`；列表搜索 q（标题/正文/标签）、类别/年龄/主题/状态/归档筛选、分页/排序、默认排除归档；详情。
  - 状态/版本：review draft→reviewed；编辑 reviewed 后 version+1、status=draft；archive 后编辑/审核/再归档 409 `RESOURCE_IMMUTABLE`；版本号正确。
  - 导入导出：export 格式/默认不含归档/`include_archived=true`；export→import 创建等量 draft v1 新 ID 且原资源不变；非法项整批 400 零写入；超过 100 项拒绝。
  - 审计：create/update/review/archive/import audit_logs action/resource_type/actor/org/resource_id/metadata 摘要；metadata 不含 body/url/summary 全文；列表/详情/export 不写审计。
  - 只读边界：`POST/PATCH/PUT/DELETE /api/admin/safety-rules` 等 405；资源暂存不改 `content/`、`activities`、`parent_feedback`；生成 mock 不受资源库影响（资源库不接入检索）。
  - 网关：错误 envelope + request_id；低阈值配置下写接口 429 `RATE_LIMITED`，读接口不受写限流；错误码映射（404/409）。
  - 表/seed：初始化 10 表含 `resources` 无 `children`；`seed --reset` 清空 resources；更新 `test_config_platform.py` 表集合/数量断言（9→10）。
- 前端：`npm run build` 通过；FastAPI `/admin/resources` SPA fallback 验证（更新 `test_frontend_hosting.py` 加路径可选或冒烟）；HTTP 冒烟登录管理员访问 `/admin/resources` 页面与 API。
- 回归：既有 154 个测试保持通过（更新表数相关断言及可能需要的新增测试计数），全量 `pytest -q` 全绿。
- 文档：PRD/ADR/Architecture/README/ACCEPTANCE_MAP/Resume-Demo 同步更新并核对无矛盾。

## Risks / Trade-offs

- **单一真源纪律**：`resources` 与 `content/` 不做自动同步；管理员在资源库编辑不会影响生成/审核结果，需在 UI/文档明确提示避免误解；未来接入生成必须另立 ADR/迁移方案。
- **编辑已审核资源重置草稿**：确保审核门不被绕过；管理员编辑 reviewed 后必须重新 review 才回到 reviewed；前端明确提示。
- **导入全有或全无**：批量校验通过后事务插入；导入强制 draft/v1，避免绕过审核或冲突版本。
- **无障碍/富文本**：仅纯文本/字符串资源（无文件上传/富文本）；满足最小后台存储需求，后续可扩展附件/渲染另立变更。
- **本地 SQLite 旧库**：`create_all` 自动补建 `resources`；旧库 9 表数据不迁移；`seed --reset` 清理 resources；已有测试表数断言需同步更新 10 表。
- **管理员限流内存态**：与现有 limiter 一致为单进程内存实现；P0 可接受，多实例另立 ADR。
- **现有只读规格**：`platform-core` 表数与 `admin-readonly` 文案需同步修改，否则与新增表/资源写 API 冲突；已在 delta specs 中声明 MODIFIED requirements。

## Migration Plan

无数据迁移（新表自动创建，旧数据不动）。实施顺序：PRD/ADR 边界与 gateway 错误码/限流配置 → `resources` 模型/seed/测试表数 → resource schema/service/API + 后端测试 → 前端 API/页面/路由 + build → 文档/README/ACCEPTANCE_MAP/Resume-Demo → 全量 pytest + 冒烟 → 提交并归档。回滚：删除新增 `resources` 模型/服务/路由/页面与测试、恢复 PRD/ADR 文档，旧库可保留空 `resources` 表或手动删除（不影响既有 9 表业务）。

## Open Questions

（无：单一真源、前端复用现有工程、只读边界、接口与状态机已按用户要求明确；如需要允许硬删除/取消归档/资源历史版本/生成接入，另立后续变更。）
