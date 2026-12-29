# Tasks

## 1. 单容器部署配置

- [x] 1.1 创建根目录 `Dockerfile`（node:24-alpine 前端构建阶段 + python:3.13-slim 运行阶段，复制 backend/content/frontend dist，非 root 65534，/data volume，healthcheck，seed+uvicorn 启动）与 `.dockerignore`（排除 .git/.env/.venv/node_modules/dist/数据库/缓存/文档等）；验证：文件存在且关键指令/路径完整
- [x] 1.2 创建根目录 `docker-compose.yml`（单服务 littlesprout、8000 端口、/data volume、JWT_SECRET 必填插值、LLM/限流/TTL/内容/前端/评测报告环境变量，无硬编码密钥）；验证：YAML 可解析且字段齐全
- [x] 1.3 新增 `backend/tests/test_deploy_config.py` 静态校验 Dockerfile/docker-compose/.dockerignore 关键约束与无硬编码密钥；验证：测试通过（本机无 Docker CLI，不执行真实 build，已在文档说明）

## 2. 端到端演示脚本

- [x] 2.1 实现 `backend/scripts/demo_flow.py`：health → 教师登录 → 班级 → 生成候选 → 保存 → 确认 → 创建家长任务 → 家长查看 → 反馈 → 班级汇总 → 管理员 overview/eval-runs；输出无密码/JWT/token/prompt 的 JSON 摘要，失败非 0；验证：脚本可导入且参数/摘要不含敏感值
- [x] 2.2 使用本地 `backend/.env`（mock）启动 uvicorn（FastAPI 同源托管 `frontend/dist`），实际运行 `python -m scripts.demo_flow` 完成全流程；验证：退出码 0，摘要包含活动/任务 ID 与各步骤成功且日志无 token

## 3. 演示/简历材料与文档

- [x] 3.1 编写 `docs/Resume-Demo-v0.1.md`：定位/架构/安全设计、本地与 Docker 演示 runbook、已验证事实（最终 pytest 数、26 快跑用例、前端构建、13 specs/75 需求）、未验证与禁止宣称清单、3–5 条事实型简历 bullet 草稿、截图清单；验证：文档包含命令、事实与边界声明，无禁止夸大表述
- [x] 3.2 更新根 `README.md` 与 `backend/README.md`（Docker/compose 用法、demo_flow、Resume-Demo 链接、当前阶段与测试数、Docker 本机未验证说明）；验证：文档命令与实际配置一致
- [x] 3.3 更新 `backend/tests/ACCEPTANCE_MAP.md`（部署配置测试、demo flow 冒烟、最终测试数、未验证 Docker/真实 DeepSeek 边界）；验证：映射准确

## 4. 最终回归与归档准备

- [x] 4.1 运行完整 `backend` pytest（既有 152 + 新增部署配置测试）并记录最终通过数；验证：`pytest -q` 全绿
- [x] 4.2 确认 `git status` 仅包含预期源码/配置/文档（node_modules/dist/.env/数据库忽略）；验证：忽略规则生效

## Workflow follow-up

- 实现、评审与验收完成后，按 OpenSpec archive 流程归档本变更并把 `container-deployment`/`demo-runbook-resume` delta specs 同步到 `openspec/specs/`。
- 归档后项目进入交付完成状态；真实 Docker 构建、真实 DeepSeek 探针、人工 rubric 评分与截图作为需要外部环境/凭据的后续人工步骤保留在 `docs/Resume-Demo-v0.1.md`。
