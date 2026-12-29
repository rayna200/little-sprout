# Proposal

## Why

P0 后端 API（基础底座、活动生命周期、匿名家长任务/反馈/班级汇总、管理只读与评测报告）已完成并归档，但还没有任何可供教师、家长、管理员使用的页面，MVP 演示无法闭环。需要按 `docs/Architecture-v0.1.md` §10 与 PRD §10 的技术选型实现 React 18 + Vite + TypeScript + Ant Design 5 + React Router 三端 SPA，并由 FastAPI 托管构建产物。

## What Changes

- 新建 `frontend/`（React 18 + Vite + TypeScript + Ant Design 5 + React Router）：
  - `/login`：教师/管理员登录。
  - `/teacher/activities`：本班活动列表 + 生成表单（班级/主题/材料/时长/备注）、展示 3 个候选及安全审核 warnings/blocked 规则、保存通过的候选为草稿。
  - `/teacher/activities/:id`：活动详情、草稿编辑（PATCH）、确认（warnings 显式确认）、归档；显示 AI 辅助生成/待教研复核声明；管理员/跨班错误处理。
  - `/teacher/classes/:id`：班级匿名汇总（计数、任务状态分布、最近反馈；无排名/无幼儿信息）。
  - 家长任务区（整合在活动详情页）：对 `approved` 活动创建任务并展示/复制 `/p/:token` 链接（仅返回一次）、任务状态列表与撤销。
  - `/p/:token`：家长移动响应式匿名页，展示标题/年龄段/家庭延伸任务/材料/安全提醒/当前反馈；提交 `done/partial/not_done` + ≤300 字反馈；404 统一友好提示；无登录/导航/其他信息。
  - `/admin`：管理只读运营页（关键计数、最近安全阻断、审计日志过滤/分页、规则摘要、内容来源、评测报告列表）；无写操作控件。
- 统一 `src/api/` fetch 封装：附加 JWT、解析统一错误（code/message/details/request_id）、401 清空会话回登录页；所有文本默认转义，不使用 `dangerouslySetInnerHTML`。
- FastAPI 静态托管：当 `frontend/dist` 存在时托管 `/assets/*` 与 SPA history fallback（`/`、`/login`、`/teacher/*`、`/p/*`、`/admin`），不遮挡 `/api/*`；支持 `FRONTEND_DIST_DIR` 覆盖；不存在时后端 API 仍正常工作。
- 补充前端构建（`npm run build`）与 FastAPI 静态托管 pytest 测试、README/验收映射更新。

**不在本变更范围：** 真实 DeepSeek provider、Docker、慢跑层人工评审结论、前端单元测试框架/E2E 自动化（P0 采用构建 + HTTP 静态托管验收与手工/浏览器检查）、管理端任何写功能。

## Capabilities

### New Capabilities

- `web-frontend`: 三端 SPA 页面与 API 交互（登录、教师活动工作流、家长匿名页、管理员只读页）、统一错误处理、安全渲染与演示声明。
- `frontend-hosting`: FastAPI 同源托管前端构建产物、SPA history fallback、`/api` 优先级与路径安全。

### Modified Capabilities

（无。）

## Impact

- 新增 `frontend/` 工程：`package.json`、`vite.config.ts`、`tsconfig.json`、`index.html`、`src/`（api、components、pages、router/main、styles）。
- 修改后端：`backend/app/core/config.py`（`frontend_dist_dir`）、`backend/app/application.py`（静态托管与 SPA fallback）、`backend/tests/`（静态托管测试）、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、根 `README.md`。
- 构建产物 `frontend/dist/` 由本地/后续 Docker 构建生成（默认 gitignore），不提交。
- 参考：`docs/Architecture-v0.1.md` §3/§10、`docs/PRD-v0.2.md` §4 M1–M7、§6 API、§9.3、§10；`docs/Ethics-Threat-Model-v0.1.md` T-10/T-11；`docs/P0-Acceptance-Cases-v0.1.md` 人工评审项与错误码。
