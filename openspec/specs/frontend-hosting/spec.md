# frontend-hosting Specification

## Purpose

让 FastAPI 在本地演示与单容器部署中以同源方式托管前端构建产物：提供静态资源、SPA 路由 history fallback，同时保证 `/api/*` 接口与统一 JSON 错误不被前端页面覆盖，并支持通过配置覆盖构建目录。

## Requirements

### Requirement: FastAPI 静态托管前端构建产物
当配置的前端构建目录（`FRONTEND_DIST_DIR`，默认项目根 `frontend/dist`）存在 `index.html` 时，应用 SHALL 在 `/assets` 路径托管静态资源，并对非 API GET 路径（`/`、`/login`、`/teacher/*`、`/p/:token`、`/admin` 等）返回 `index.html` 作为 SPA history fallback，且静态资源内容类型正确；构建目录不存在时 MUST 不影响任何 `/api/*` 接口正常工作。

#### Scenario: SPA 路由返回 index.html
- **WHEN** 构建目录存在 `index.html` 与 `assets/app.js`，客户端请求 `GET /teacher/activities` 与 `GET /p/some-token`
- **THEN** 均返回 200 与 `index.html` 内容，请求 `GET /assets/app.js` 返回该静态资源

#### Scenario: 无构建产物时 API 正常
- **WHEN** 构建目录不存在
- **THEN** `/api/health` 等 API 仍正常响应，SPA 路由不托管

### Requirement: API 优先级与路径安全
静态托管 MUST NOT 拦截已注册的 `/api/*` 路由；未知 `/api/*` 路径 MUST 返回统一 JSON 错误响应而非 `index.html`；SPA fallback 解析静态文件时 MUST 防止路径穿越（规范化后不得访问构建目录之外的文件），不存在对应静态文件的非 API GET 路径回退到 `index.html`。

#### Scenario: 未知 API 路径仍返回 JSON 错误
- **WHEN** 客户端请求 `GET /api/does-not-exist`
- **THEN** 返回 404 与统一 JSON 错误结构（含 `error.code`、`request_id`），不返回 HTML

#### Scenario: 路径穿越被阻止
- **WHEN** 客户端请求包含 `../` 的非 API 路径试图读取构建目录外文件
- **THEN** 不返回构建目录外文件，回退到 `index.html` 或拒绝访问
