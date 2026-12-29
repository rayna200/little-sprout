# container-deployment Specification

## Purpose

提供可复现的单容器交付：用多阶段 Dockerfile 构建前端静态资源与后端运行时，以非 root 用户运行 FastAPI 同源托管 API 与 SPA，SQLite 持久化到 volume，并由 docker-compose 统一注入环境变量、端口与健康检查；不内置任何密钥。

## Requirements

### Requirement: 多阶段 Dockerfile 单容器构建
`Dockerfile` SHALL 使用 `node:24-alpine` 阶段执行 `npm ci` 与 `npm run build` 构建 `frontend/`，再以 `python:3.13-slim` 为基础镜像安装 `backend/requirements.txt` 锁定依赖，复制 `backend/`、`content/` 与构建后的 `frontend/dist`，以非 root 用户（UID/GID 65534）运行，暴露 8000 端口，使用 `/data` 作为 SQLite 数据目录并支持挂载 volume，启动时执行 `python -m app.seed` 与 `uvicorn app.main:app --host 0.0.0.0 --port 8000`；容器 MUST 提供 `/api/health` 健康检查，MUST NOT 在镜像中内置 `.env`、API key、JWT 密钥或数据库文件。

#### Scenario: 构建阶段与运行时复制路径
- **WHEN** 检查 `Dockerfile`
- **THEN** 存在前端构建与后端运行时两个阶段，构建产物复制到 `/app/frontend/dist`，后端从 `/app/backend` 启动且 `CONTENT_DIR=/app/content`、`FRONTEND_DIST_DIR=/app/frontend/dist`、`DATABASE_URL` 指向 `/data/little_sprout.db`

#### Scenario: 无密钥内置且非 root
- **WHEN** 检查镜像构建配置与文件
- **THEN** 不包含硬编码 API key/JWT_SECRET，运行用户为非 root（65534），健康检查调用 `/api/health`

### Requirement: docker-compose 单服务与环境变量契约
`docker-compose.yml` SHALL 定义单个 `littlesprout` 服务：构建当前目录 Dockerfile，映射 `8000:8000`，挂载持久化 volume 到 `/data`，通过环境变量提供 `JWT_SECRET`（必须设置且非默认，未设置时 compose 报错）、`LLM_PROVIDER`（默认 mock）、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`、`LLM_TIMEOUT_SECONDS`、`LLM_MAX_OUTPUT_TOKENS`、`LLM_JSON_MODE`、TTL/限流与 `EVALS_REPORTS_DIR`；compose 文件 MUST NOT 包含真实密钥。

#### Scenario: compose 配置完整且强制 JWT_SECRET
- **WHEN** 解析 `docker-compose.yml`
- **THEN** 服务端口、volume、环境变量与健康依赖齐全，`JWT_SECRET` 使用必填插值语法且无硬编码密钥

### Requirement: .dockerignore 构建上下文排除
`.dockerignore` SHALL 排除 `.git`、`.env`（含 `backend/.env`）、`backend/.venv`、`frontend/node_modules`、`frontend/dist`、数据库文件、Python/pytest 缓存、`graphify-out`、`.scratch`、`openspec`、`docs` 等非运行时内容，避免将密钥、本地环境和冗余文件发送到构建上下文。

#### Scenario: 构建上下文排除敏感与冗余文件
- **WHEN** 检查 `.dockerignore`
- **THEN** 包含 `.git`、`.env`、`backend/.venv`、`frontend/node_modules`、`frontend/dist`、`*.db`、`__pycache__` 等排除项
