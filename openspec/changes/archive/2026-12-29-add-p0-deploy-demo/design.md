# Design

## Context

后端（FastAPI + SQLite + mock/DeepSeek provider + evals）、前端（React 18/Vite/TS/AntD 5 构建产物位于 `frontend/dist`）与管理只读/评测 API 均已实现；FastAPI 已支持 `FRONTEND_DIST_DIR`、`CONTENT_DIR`、`EVALS_REPORTS_DIR` 配置。本变更补齐 Docker 单容器、compose、端到端演示脚本与演示/简历文档。本机 `docker` CLI 不存在（`docker: command not found`），因此 Docker 配置交付并通过静态测试/结构检查验证，无法在本机执行真实 `docker build/run`，文档与最终总结需明确这一点。

## Goals / Non-Goals

**Goals:**

- 交付根目录 `Dockerfile`、`.dockerignore`、`docker-compose.yml`，可按 `docs/Architecture-v0.1.md` §12.3 多阶段构建前端 + Python 运行 FastAPI 单容器，同源托管 SPA，SQLite 放 `/data` volume，非 root 运行，healthcheck，不内置密钥。
- 交付 `backend/scripts/demo_flow.py`，一条命令驱动完整 P0 演示闭环并输出无敏感信息摘要。
- 交付 `docs/Resume-Demo-v0.1.md`（runbook + 已验证事实 + 未验证边界 + 简历 bullet 草稿），并更新根/后端 README。
- 静态测试 `test_deploy_config.py` 覆盖 Dockerfile/compose/.dockerignore 关键约束；执行本地 uvicorn + 构建前端 + demo_flow 实际冒烟验证。

**Non-Goals:**

- 不修改业务代码/契约；不新增依赖；不引入 Nginx/Redis/PostgreSQL/多容器编排。
- 不在本机执行真实 Docker 构建/容器运行（无 Docker CLI），不声称已验证镜像可构建/启动；在文档中注明需在 Docker 环境执行。
- 不运行真实 DeepSeek API 探针（无真实 key）；不在简历材料中虚构未实测量化指标、真实园所试点或儿童发展效果。

## Decisions

### 1. Dockerfile 多阶段单容器

- 前端阶段：`node:24-alpine`，`WORKDIR /build/frontend`，先 `COPY frontend/package.json frontend/package-lock.json`，`npm ci`，再 `COPY frontend/`，`npm run build` 产出 `/build/frontend/dist`。
- 运行阶段：`python:3.13-slim`；`WORKDIR /app`；先复制 `backend/requirements.txt` 并 `pip install --no-cache-dir -r` 利用层缓存；再复制 `backend/` 到 `/app/backend`、`content/` 到 `/app/content`、前端构建产物到 `/app/frontend/dist`。
- 非 root：`RUN mkdir -p /data && chown 65534:65534 /data`，`USER 65534:65534`（镜像内置 nobody 数值 UID/GID；无需 useradd）。
- 运行时环境：`CONTENT_DIR=/app/content`、`FRONTEND_DIST_DIR=/app/frontend/dist`、`DATABASE_URL=sqlite:////data/little_sprout.db`；`WORKDIR /app/backend`；`EXPOSE 8000`；`HEALTHCHECK` 用 Python 标准库 `urllib.request.urlopen("http://127.0.0.1:8000/api/health")`；`CMD ["sh","-c","python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]`。
- 注意：seed 需要有效 `JWT_SECRET` 环境变量（启动配置校验），compose 强制传入；容器内 `/app/backend/evals/reports` 有基线报告（由仓库复制），`EVALS_REPORTS_DIR` 指向该目录。

### 2. .dockerignore

- 排除：`.git`、`.gitignore`、`.env`、`backend/.env`、`backend/.venv`、`backend/.pytest_cache`、`**/__pycache__`、`**/*.pyc`、`backend/*.db*`、`frontend/node_modules`、`frontend/dist`、`graphify-out`、`.scratch`、`.agents`、`.zcode`、`openspec`、`docs`。
- 不排除 `backend/evals/reports/*.json`（管理端 eval-runs 演示需要）、`content/`、`backend/tests` 可保留或排除？`backend/` 整体复制，测试文件随复制但不影响运行；简单保留；若排除需精确；保持简单不排除 backend/tests（镜像体积小）。
- `.dockerignore` 不排除 `backend/.env.example`（模板不含密钥）。

### 3. docker-compose.yml

- 单服务 `littlesprout`：`build: .`、`image: little-sprout:local`、`ports: ["8000:8000"]`、volume `littlesprout-data:/data`、`restart: unless-stopped`。
- `environment`：`DATABASE_URL=sqlite:////data/little_sprout.db`、`JWT_SECRET: "${JWT_SECRET:?JWT_SECRET must be set to a non-default secret}"`、`LLM_PROVIDER: ${LLM_PROVIDER:-mock}`、`LLM_BASE_URL/LLM_API_KEY/LLM_MODEL` 透传（默认空/默认 url）、`LLM_TIMEOUT_SECONDS=45`、`LLM_MAX_OUTPUT_TOKENS=2048`、`LLM_JSON_MODE=true`、`PARENT_TASK_TTL_DAYS=7`、`PARENT_RATE_LIMIT_REQUESTS=60`、`PARENT_RATE_LIMIT_WINDOW_SECONDS=60`、`GENERATION_RATE_LIMIT_SECONDS=30`、`CONTENT_DIR=/app/content`、`FRONTEND_DIST_DIR=/app/frontend/dist`、`EVALS_REPORTS_DIR=/app/backend/evals/reports`。
- 不包含任何硬编码密钥；无 `version:`（Compose v2 可选）。

### 4. 演示脚本

- `backend/scripts/demo_flow.py`：使用 `httpx.Client(base_url=..., timeout=...)`；函数 `run_demo(base_url, ...) -> dict` 与 CLI `main(argv)`。
- 参数：`--base-url`（默认 `http://127.0.0.1:8000`）、`--class-id`（可选，默认取教师第一个班级）、`--theme`（默认沉与浮）、`--materials`（默认 `透明水盆,清水,大块塑料积木`）；演示账号从环境变量 `DEMO_TEACHER_USERNAME`/`DEMO_TEACHER_PASSWORD`（默认 demo 凭据）与 `DEMO_ADMIN_*` 读取，不打印。
- 步骤与断言：health→login teacher→classes→generate（断言 ≥1 passed 候选）→save→approve（warnings_acknowledged=true；若活动无 warnings 也传 true 被后端接受）→create parent task（取 url 中 token，仅内存使用不打印）→GET parent task（断言 title 且无 org/class/teacher 字段）→POST feedback done →GET parent task 断言反馈状态 →class overview 断言任务数≥1 →admin login→admin overview→admin eval-runs；返回摘要 `{status:"ok", steps:[...], activity_id, task_id, class_id, candidates, overview_counts}`，不含密码/token/JWT/prompt/key；失败抛 `RuntimeError`（消息仅状态码/错误码/步骤名，不含响应原文中的敏感字段）或 main 捕获打印 `{status:"error", step, message}` 并返回 1。
- 输出：打印 JSON 摘要（无 token）；退出码 0/1。

### 5. 简历/演示文档

- `docs/Resume-Demo-v0.1.md` 包含：
  - 一句话定位、当前阶段、架构/目录摘要、安全/隐私设计要点、能力 spec 统计（13 个主 spec / 75 条要求，取自 `openspec list --specs`）。
  - 演示 runbook：本地 mock（venv、.env、seed、uvicorn、构建前端、`python -m scripts.demo_flow`、evals fast/slow）；Docker（`JWT_SECRET=... docker compose up --build`、`docker compose exec ... python -m scripts.demo_flow` 或宿主 `--base-url http://127.0.0.1:8000`）；环境变量说明；真实 DeepSeek 探针（填写 key/model 后 `python -m scripts.deepseek_probe`）。
  - 已验证事实（截至本次）：后端 pytest 152+2=154 passed（以最终运行为准，写死最终结果）、快跑评测 26 条 passed、前端构建成功（记录构建产物体积）、HTTP 冒烟通过；不写未实测数字。
  - 未验证/禁止宣称清单：无真实园所试点/教师反馈；无儿童发展效果；真实 DeepSeek 未联网验证（adapter 仅 mock HTTP 测试，model id/JSON/成本/延迟待 key 探针）；Docker 未在本机构建运行（需 Docker 环境验证）；内容/规则为初稿待教研复核；慢跑层人工 rubric 未评分；性能目标（mock<1s/API P95<500ms 等）未做系统压测。
  - 3–5 条简历 bullet 草稿（可复核事实：单容器全栈、确定性安全引擎、匿名家长链路、双轨评测 154 tests/26 fast cases、OpenSpec 13 specs 75 requirements、前端三端），标注“发布前按真实演示结果调整，勿写未验证指标”。
  - 截图建议清单（登录、活动生成候选、详情审核/家长链接、班级汇总、家长移动页、管理只读页、评测报告），说明本机未自动截图时手动补充。
- 根 README 增加 Docker 与 demo 脚本章节、链接简历文档、当前阶段；backend README 增加 demo_flow 与 Docker 注意事项。

### 6. 测试与验证

- 新增 `backend/tests/test_deploy_config.py`：
  - 读取仓库根 `Dockerfile`、`.dockerignore`、`docker-compose.yml`（用 `yaml.safe_load`）；断言 Dockerfile 含 `FROM node:24-alpine AS`、`FROM python:3.13-slim`、`npm ci`、`npm run build`、`USER 65534`、`HEALTHCHECK`、`/api/health`、`EXPOSE 8000`、`CONTENT_DIR=/app/content`、`FRONTEND_DIST_DIR=/app/frontend/dist`、`/data/little_sprout.db`、`app.seed`、`uvicorn`；不包含真实 key 模式（如 `sk-` 长串或 `JWT_SECRET=change-me` 之外硬编码真实值——断言无 `sk-` 字样）；compose 单服务、端口、volume、环境变量含 `JWT_SECRET` 必填语法 `${JWT_SECRET:?`、`LLM_PROVIDER` 默认 mock、`CONTENT_DIR` 等；`.dockerignore` 含排除项 `.git`、`backend/.venv`、`frontend/node_modules`、`frontend/dist`、`*.db`、`__pycache__`、`.env`。
  - 注意 Docker 本机不可用：测试只做静态配置校验，不执行 docker build。
- 实机验证：`npm run build`（已生成 dist）、启动 uvicorn（使用 `.env`，mock）、运行 `python -m scripts.demo_flow` 验证完整流程成功且输出无 token；运行 `pytest -q` 全量通过；可选运行 fast evals 生成基线已存在。
- 回归：现有 152 个测试 + 新增静态部署测试全部通过。

## Risks / Trade-offs

- **Docker 未在本机实测**：无 Docker CLI；配置按官方镜像/路径静态检查与测试覆盖，真实 `docker compose up --build` 需在具备 Docker 的环境验证（可能需调基础镜像 tag/网络/权限）。文档与总结如实标注。
- **真实 DeepSeek 未联网验证**：无 API key；简历材料不得写真实模型效果/成本/延迟；探针脚本供用户后续核对。
- **演示脚本修改本地数据**：会在 demo 数据库新增活动/任务/反馈，属演示数据（可 `python -m app.seed --reset` 重建）；不输出 token；管理员/教师 demo 凭据仅本地演示。
- **镜像体积与依赖安装**：`python:3.13-slim` + 依赖 + 前端 dist 约数百 MB；P0 演示可接受；`requirements.txt` 为 pip freeze 含平台相关包（Windows 生成），Linux 镜像安装可能需验证/重生成 Linux lock（风险项：`colorama` 等跨平台包通常可装；需 Docker 环境确认；文档注明）。
- **Compose `JWT_SECRET` 必填**：未设置时 compose 报错而非默认弱密钥，符合安全要求但初次使用者需按 README 设置。

## Migration Plan

纯新增部署/演示/文档文件与测试，无业务/数据迁移。实施顺序：Dockerfile/.dockerignore/compose + 静态测试 → demo_flow 脚本 → 本地 uvicorn + 构建产物 + demo_flow 实机冒烟 → Resume-Demo 文档与 README → 全量 pytest → 归档。回滚：删除新增部署/演示/文档文件与测试即可。

## Open Questions

- 真实 Docker 环境下的 `docker compose up --build` 与 Python 3.13 slim 下 `pip freeze` 跨平台依赖兼容性需在用户 Docker 环境验证；若 Windows 生成的 requirements 在 Linux 安装失败，需在 Linux 重新生成/调整锁定方式（另立小修）。
- 截图与真实模型探针/人工 rubric 评分需用户后续在有 key/浏览器/Docker 的环境补充。
