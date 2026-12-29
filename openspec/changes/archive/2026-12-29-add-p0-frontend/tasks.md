# Tasks

## 1. 前端脚手架与构建

- [x] 1.1 创建 `frontend/` 工程（`package.json`、`vite.config.ts`、`tsconfig.json`、`index.html`、`src/main.tsx`、`src/App.tsx`、`src/styles.css`），安装 React 18 / React DOM 18 / Ant Design 5 / React Router 6 / Vite / TypeScript 依赖并确保 `npm install` 成功；验证：依赖安装成功、`node_modules` 不被 git 跟踪
- [x] 1.2 配置 Vite `/api` 代理到 `http://127.0.0.1:8000`、构建输出 `dist/` 与 `npm run build`（`tsc --noEmit && vite build`）脚本；验证：`npm run build` 通过并生成 `frontend/dist/index.html`

## 2. API 客户端、类型与认证

- [x] 2.1 实现 `src/api/client.ts`（JWT 附加、统一错误解析 `error.code/message/details/request_id`、401 清会话回登录）、`src/api/types.ts`、`src/api/endpoints.ts` 与 `src/constants.ts`（P0 主题年龄矩阵）；验证：TypeScript 编译通过，无 `dangerouslySetInnerHTML`
- [x] 2.2 实现 `/login` 登录页、会话存储与 `RequireAuth` 路由守卫（教师/管理员角色分流、未登录跳转、登出清会话、演示声明）；验证：登录成功后按角色跳转，未登录访问受保护路由跳 `/login`

## 3. 教师端页面

- [x] 3.1 实现 `/teacher/activities`：班级加载、生成表单（班级/主题按年龄段/材料/时长/备注）、loading 与统一错误（含 `SAFETY_BLOCKED` 规则列表）、3 个候选卡片展示安全审核与来源、仅通过候选可保存为草稿、跳转详情；验证：构建通过并与后端 API 契约一致
- [x] 3.2 实现 `/teacher/activities/:id`：详情展示、草稿可编辑字段 PATCH、warnings 显式确认后 approve、approved 禁用编辑/归档、archived 只读、AI 辅助/待教研复核声明；验证：构建通过且错误/阻断分支有提示
- [x] 3.3 在活动详情页实现家长任务区（仅 approved 可创建并展示/复制一次性 `/p/:token` 链接、任务列表、撤销）与 `/teacher/classes/:id` 班级匿名汇总页（计数、六项状态分布、最近反馈、无排名/幼儿信息提示）；验证：构建通过、无 token_hash/身份字段展示

## 4. 家长端与管理端页面

- [x] 4.1 实现 `/p/:token` 移动响应式匿名页：加载快照、展示白名单字段、反馈表单（done/partial/not_done + ≤300 字计数 + 隐私提示）、提交后刷新反馈、404 `TASK_NOT_FOUND` 统一友好提示、无登录导航；验证：构建通过且默认转义无 `innerHTML`
- [x] 4.2 实现 `/admin` 只读运营页：计数与最近安全阻断、审计日志过滤/分页、规则摘要、内容来源、评测报告列表；无任何写操作控件；验证：构建通过且仅调用管理员 GET 端点

## 5. FastAPI 静态托管与测试

- [x] 5.1 在 `Settings` 增加 `frontend_dist_dir`（默认 `<repo>/frontend/dist`、`FRONTEND_DIST_DIR` 可覆盖、空值回退/校验），在 `application.py` 实现 `/assets` 静态托管与 SPA catch-all fallback，保持 `/api/*` 优先、未知 API 返回 JSON 错误、阻止路径穿越、无 dist 时 API 正常；验证：既有后端配置/API 行为不回归
- [x] 5.2 新增 `backend/tests/test_frontend_hosting.py` 覆盖 SPA fallback、assets content-type、API 优先/未知 API JSON、路径穿越与无 dist 场景；运行完整 `backend` pytest 确保全绿；验证：`pytest -q` 全绿并记录测试总数
- [x] 5.3 执行 `npm run build` 生成真实 `frontend/dist`，启动本地 uvicorn 做 HTTP 冒烟验证 SPA 入口、静态资源与主要 API 可达（并检查构建产物中无 `dangerouslySetInnerHTML`）；验证：冒烟脚本通过

## 6. 文档与归档准备

- [x] 6.1 更新 `backend/README.md`（前端构建/本地开发/静态托管说明）、`backend/tests/ACCEPTANCE_MAP.md`（前端页面与静态托管覆盖、剩余未覆盖项）、根 `README.md`（当前阶段、运行方式、测试数）；验证：文档命令可直接执行
- [x] 6.2 确认 `git status` 仅包含预期源码/文档（`frontend/node_modules` 与 `frontend/dist` 被忽略），准备提交与 OpenSpec archive；验证：检查 `.gitignore` 忽略生效

## Workflow follow-up

- 实现、评审与验收完成后，按 OpenSpec archive 流程归档本变更并把 `web-frontend`/`frontend-hosting` delta specs 同步到 `openspec/specs/`。
- 归档后按既定顺序继续：真实 DeepSeek provider → Docker/演示/简历材料。
