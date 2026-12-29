# Design

## Context

后端 P0 API（含活动、家长任务、班级汇总、管理员只读与评测报告）均已实现并归档，仓库尚无 `frontend/`。本设计按 `docs/Architecture-v0.1.md` §3/§10 与 PRD §10 实现三端 SPA 并由 FastAPI 同源托管；`/p/:token` 页面只使用公开家长 API，管理端只读 API，教师端调用既有教师接口。

## Goals / Non-Goals

**Goals:**

- `frontend/` 可独立开发（Vite dev server 代理 `/api` 到 8000）与构建（`npm run build` 生成 `dist/`）。
- 三端核心流程可用：教师登录/生成/保存/编辑/确认/归档/家长任务/班级汇总；家长匿名查看与反馈；管理员只读运营与评测页。
- FastAPI 同源托管 `frontend/dist`，SPA history fallback 不影响 `/api/*`，路径安全。
- 统一错误处理、默认转义、演示声明与匿名边界。

**Non-Goals:**

- 不引入 Next.js/SSR/Tailwind/Redux/额外 UI 库；不做多语言。
- 不新增后端业务能力（仅静态托管配置与测试）；不改动既有 API 契约。
- 不做前端自动化 E2E 框架；P0 以 TypeScript 构建通过 + FastAPI 静态托管测试 + HTTP 冒烟验证页面/资源可访问为验收。

## Decisions

### 1. 工程与依赖

- `frontend/package.json`：React 18、React DOM 18、Ant Design 5、React Router 6、Vite、`@vitejs/plugin-react`、TypeScript、`@types/react`/`@types/react-dom`；不引入 Tailwind/状态库。
- `vite.config.ts`：`server.proxy` 将 `/api` 代理到 `http://127.0.0.1:8000`；`build.outDir = "dist"`。
- `tsconfig.json` 严格模式；`npm run build = tsc --noEmit && vite build`；`npm run dev = vite`。
- `.gitignore` 已有 `dist/` 与 `node_modules/`（根目录规则对子目录生效），构建产物/依赖不入库。

### 2. API 封装与认证

- `src/api/client.ts`：基于 `fetch` 的 `request<T>(path, options)`；自动附加 `Authorization: Bearer <token>`；统一解析 `{error:{code,message,details},request_id}` 为 `ApiError`（含 status/code/message/details/requestId）；网络错误映射通用提示；401 自动清除本地 token/user 并跳转 `/login`（通过 `onUnauthorized` 回调或 `window.location.assign("/login")`）。
- 会话存储 `localStorage` 键 `littlesprout_token`、`littlesprout_user`（仅 JWT 与不含敏感信息的 user 对象）；登出清除；不存密码/家长 token。
- `src/api/types.ts` 定义与后端 Pydantic 契约对应的 TypeScript 类型（Auth/Class/Activity/Candidate/SafetyReview/ParentTask/Overview/Admin/Eval 等）。
- `src/api/endpoints.ts` 封装各端点调用。

### 3. 路由与页面

- `src/App.tsx` 使用 `BrowserRouter` + `ConfigProvider`（AntD 主题，主色绿色系）；`main.tsx` 引入 `antd/dist/reset.css` 与 `styles.css`。
- 路由：`/login`、`/teacher/activities`、`/teacher/activities/:id`、`/teacher/classes/:id`、`/p/:token`、`/admin`，`/` 重定向根据登录角色到教师端/管理端/登录；未知路径重定向 `/login`。
- 权限守卫组件：`RequireAuth role="teacher"|"admin"`；无 token 或角色不符跳转 `/login` 或显示无权限提示（前端仅展示控制，后端继续校验）。
- **登录页**：用户名/密码表单；错误展示统一消息；成功后按 `user.role` 跳转；页面展示演示账号提示（`teacher_demo`/`admin_demo`，仅本地 demo）与演示声明。
- **教师活动列表页**：加载 `/api/classes`（取教师班级）与 `/api/activities`；顶部班级选择、跳转班级汇总、生成表单（班级→年龄段、主题下拉按 P0 矩阵过滤、材料逗号输入、时长数字、备注）；提交调用 `/api/activities/generate`，loading/错误展示（`SAFETY_BLOCKED` 展示 `details.blocked_rules`）；候选卡片展示内容、来源、安全审核（warnings/blocked_rules）；`passed` 可保存（`POST /api/activities` 后跳转详情），`blocked` 禁用保存；活动表格展示状态与进入详情链接。
- **主题矩阵**：`src/constants.ts` 内置 P0 主题-年龄矩阵（`3-4`：沉与浮/影子变变变/声音从哪里来/颜色变变变；`4-5`：沉与浮/影子变变变/磁铁吸什么/种子发芽；`5-6`：磁铁吸什么/种子发芽/纸张站起来/光与透明），与 `content/` 一致；切换班级时重置不支持的 theme。
- **教师活动详情页**：加载 `/api/activities/:id`；状态标签、AI 辅助声明；草稿编辑表单（标题、领域、时长、材料逗号分隔、步骤/安全提示/观察指标按行分隔、家庭延伸、requires_adult 固定说明）提交 `PATCH`；有 warnings 时展示警告并需勾选“我已确认以上警告”后 `POST approve {warnings_acknowledged:true}`；`approved` 禁用编辑并显示归档按钮；`archived` 只读；所有错误统一展示；展示当前版本内容/最新审核/来源。
- **家长任务区**：显示于活动详情页（`approved` 可创建）；创建成功后仅在当前状态展示 `/p/{token}` 完整链接与复制按钮（不持久化、不写日志）；任务列表显示派生状态、过期时间、反馈摘要，提供撤销按钮；不展示 `token_hash`。
- **班级汇总页**：`GET /api/classes/:id/overview`；统计卡片（活动/已确认/任务数）、六项状态分布（卡片/列表）、最近反馈表格（活动标题/状态/反馈文本/时间）；显示“反馈仅本班教师可见，请勿在反馈中填写儿童个人信息”提示；不提供排名/幼儿信息。
- **家长页 `/p/:token`**：独立布局（无教师/管理员导航），移动优先最大宽度约 640px；加载 `GET /api/parent/tasks/:token`；404 `TASK_NOT_FOUND`（含过期/撤销）显示统一 `Result`“任务不存在或已失效”；展示标题、年龄段、家庭延伸、材料列表、安全提醒、已有反馈；表单 Radio `done/partial/not_done`、可选 `TextArea maxLength=300 showCount`、隐私提示“请勿填写孩子姓名等个人信息”；提交 `POST feedback` 后更新展示并用 `message.success` 提示；出错展示统一消息。
- **管理页 `/admin`**：管理员只读；加载 overview、audit logs、safety-rules、content-sources、eval-runs；展示计数卡片、最近安全阻断列表、审计表格（action/resource_type 过滤与分页）、规则摘要（版本/规则计数/年龄门阈值）、内容来源（模板/指南表格）、评测报告（列表与 summary/用例通过数）；页面无任何修改按钮；请求错误统一提示。
- 文本全部经 React 默认转义；严禁 `dangerouslySetInnerHTML`/`innerHTML`；不 console.log token/password。

### 4. FastAPI 静态托管

- 配置新增 `frontend_dist_dir`（默认 `<repo>/frontend/dist`，环境变量 `FRONTEND_DIST_DIR`，空值回退默认），`Settings` 校验非空。
- `create_app` 在注册完所有 `/api` 路由后：
  - 若 `dist/index.html` 存在：`app.mount("/assets", StaticFiles(directory=dist/assets), name="frontend-assets")`（若 `assets` 目录存在）；
  - 增加 GET catch-all 路由 `/{full_path:path}`（`include_in_schema=False`）：
    - `full_path` 为 `api` 或 `api/...` 时返回统一 JSON 404（`INVALID_INPUT` / “接口不存在”，含 `request_id`），不返回 HTML；
    - 解析 `(dist / full_path).resolve()`，若为位于 `dist` 目录内的真实文件则 `FileResponse`（含正确媒体类型）；否则返回 `index.html`（SPA fallback）；
    - 路径穿越（resolve 后不在 dist 内）不得读取外部文件，回退 `index.html`。
  - 若 dist 不存在：不注册 catch-all，API 行为与之前一致。
- 不拦截 `/docs`/`/openapi.json`（FastAPI 内置路由先注册）。

### 5. 测试与验证

- 后端新增 `tests/test_frontend_hosting.py`：临时 dist 目录（`index.html` + `assets/app.js`）验证 `/teacher/activities`、`/p/token`、`/admin` 返回 index；`/assets/app.js` 返回 200 且 JS content-type；`/api/health` 正常；未知 `/api/does-not-exist` 返回 JSON 错误非 HTML；路径穿越不返回外部文件；无 dist 时 API 正常且 SPA 路径 404 JSON。
- 前端验收：`npm install` 成功、`npm run build`（`tsc --noEmit && vite build`）成功生成 `frontend/dist`；使用 FastAPI 托管构建产物并 HTTP 冒烟验证首页/静态资源/SPA 路由与主要 API 连通；检查 `dangerouslySetInnerHTML` 不存在、无硬编码密钥。
- 回归：后端既有 137 个测试保持通过；文档更新 README/ACCEPTANCE_MAP/根 README。

## Risks / Trade-offs

- **浏览器 E2E 自动化未引入**：P0 靠构建 + 后端静态托管测试 + HTTP 冒烟 + 人工浏览器检查；后续可加 Playwright（另立变更）。
- **AntD 构建产物较大**：演示项目可接受，按路由拆分非 P0 要求。
- **JWT 存 localStorage**：XSS 风险由 React 默认转义、无 `dangerouslySetInnerHTML`、CSP（后续部署可加）与短演示会话控制；P0 接受，生产化应使用 httpOnly cookie/CSRF 防护并另立 ADR。
- **主题矩阵硬编码在前端**：与 `content/` 同步维护，后续可提供公开主题接口（P1）；若内容变更需同步更新 `constants.ts`。
- **家长 token 仅创建响应返回一次**：页面只保存在内存状态供复制；刷新后无法恢复，需撤销重建（与后端设计一致）。

## Migration Plan

新增 `frontend/` 与后端静态托管配置；无数据库迁移。实施顺序：脚手架与依赖安装 → api/types/constants/auth → 教师端页面 → 家长页 → 管理页 → 后端静态托管与测试 → 构建与冒烟 → 文档与归档。回滚：删除 `frontend/`、移除静态托管配置/路由/测试即可恢复纯 API 后端。

## Open Questions

- 生产级会话安全（httpOnly cookie/CSRF）与 CSP 留待部署硬化阶段；P0 保持 JWT localStorage 与默认转义。
- 是否需要教师端活动列表服务端分页 UI（当前可直接显示前端分页/本地分页）留待实际数据量评估。
