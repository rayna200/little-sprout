# Proposal

## Why

P0 功能、前后端、评测与真实 provider adapter 均已实现并归档，但还缺少可复现的单容器部署与演示交付物：没有 Dockerfile/docker-compose、没有一键端到端演示脚本，也没有基于实际测试结果的演示/简历材料（且不得夸大或虚构真实园所/真实模型结果）。需要补齐最后一块交付能力，使项目可以一条命令构建运行并可用于演示与简历写作。

## What Changes

- 新增单容器部署：
  - `Dockerfile` 多阶段构建：`node:24-alpine` 构建 `frontend/`，`python:3.13-slim` 安装锁定后端依赖并复制 `backend/`、`content/`、`frontend/dist`，以非 root 用户（65534）运行，SQLite 数据目录 `/data` 挂载 volume，内置 `/api/health` 健康检查，启动执行 `python -m app.seed` + `uvicorn app.main:app --host 0.0.0.0 --port 8000`。
  - `.dockerignore` 排除 `.git`、`node_modules`、`dist`、`.venv`、`.env`、数据库、缓存、文档/OpenSpec 等无关大文件。
  - `docker-compose.yml` 单服务映射 `8000:8000`，通过环境变量注入 `JWT_SECRET`（必填）、`LLM_*`（默认 mock）、限流/TTL/报告目录等配置，挂载命名 volume 保存 SQLite；不内置任何密钥。
- 新增端到端演示脚本 `backend/scripts/demo_flow.py`：对运行中的服务执行 `/api/health` → 教师登录 → 获取班级 → mock 生成 3 候选 → 保存 → 确认（warning ack）→ 创建家长任务 → 家长匿名查看 → 提交反馈 → 班级汇总 → 管理员 overview/eval-runs 检查；输出摘要 JSON，不输出密码、JWT、家长 token 或完整 prompt；失败返回非 0。
- 新增文档：
  - `docs/Resume-Demo-v0.1.md`：演示 runbook（本地 mock / Docker）、已验证事实、禁止宣称边界、简历 bullet 草稿（只使用真实可复核数字）。
  - 更新根 `README.md`（Docker 与演示脚本入口、当前阶段、测试数）与 `backend/README.md`（演示脚本、部署说明与“Docker 未在本机验证”说明）。
- 新增 `backend/tests/test_deploy_config.py`：静态校验 Dockerfile 多阶段/复制路径/非 root/healthcheck、`docker-compose.yml` 结构与必填环境变量、`.dockerignore` 关键排除项与无硬编码密钥；实际 `docker build/run` 因本机无 Docker CLI 无法执行，需在具备 Docker 的环境运行（文档说明）。

**不在本变更范围：** 修改后端/前端/评测业务行为；购买或内置真实 DeepSeek key；真实园所试点；本机无法执行的 Docker 镜像构建（仅交付配置与静态校验，诚实标注未运行）。

## Capabilities

### New Capabilities

- `container-deployment`: 单容器多阶段 Dockerfile、`.dockerignore`、`docker-compose.yml` 与运行配置契约（端口、健康检查、SQLite volume、非 root、无密钥内置）。
- `demo-runbook-resume`: 可重复的端到端演示脚本、演示 runbook 与基于真实结果的简历材料/边界声明。

### Modified Capabilities

（无：既有前后端与业务契约不变。）

## Impact

- 新增文件：`Dockerfile`、`.dockerignore`、`docker-compose.yml`、`backend/scripts/demo_flow.py`、`docs/Resume-Demo-v0.1.md`、`backend/tests/test_deploy_config.py`。
- 修改：根 `README.md`、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`。
- 依赖：不新增运行时依赖；Docker 基础镜像仅在构建时拉取 `node:24-alpine` 与 `python:3.13-slim`（本机无 Docker，未实际拉取/构建）。
- 参考：`docs/Architecture-v0.1.md` §12（部署与本地运行）、`docs/PRD-v0.2.md` §9.3（MVP 验收清单）、§11.2（简历表述边界）、§12（里程碑 M4/M5）。
