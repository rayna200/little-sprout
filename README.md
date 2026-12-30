# 芽芽科学 / LittleSprout

> GitHub: https://github.com/rayna200/little-sprout

面向 3–6 岁幼儿园教师的科学探究活动与家园共育助手。

当前阶段：P0 全栈（后端、家长任务、管理只读与双轨评测、显式网关层、受控工具层与内容质量 rubric、管理员资源库 CRUD、三端 SPA、真实 DeepSeek V4 Pro 验证、Docker 配置、演示脚本与简历材料）已完成；Docker 镜像需在具备 Docker 的环境验证，内容待教研复核。

## 本地运行（P0 后端，mock 模式）

```bash
cd F:\little-sprout\backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env   # 编辑 .env：把 JWT_SECRET 改为非默认值；LLM_PROVIDER=mock
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

- 前端构建与开发：`cd frontend && npm install && npm run build`（产物 `frontend/dist` 由 FastAPI 同源托管；开发模式 `npm run dev` 代理 `/api` 到 8000）。
- 详细步骤、演示账号（`teacher_demo` / `admin_demo`）与接口说明见 [backend/README.md](backend/README.md)。
- 测试：`cd backend && .venv\Scripts\python -m pytest -q`（当前 168 passed）；验收映射见 [backend/tests/ACCEPTANCE_MAP.md](backend/tests/ACCEPTANCE_MAP.md)。
- 内容质量 rubric：评分表/合并 CLI 与流程见 [backend/evals/scores/README.md](backend/evals/scores/README.md)；真实慢跑报告已记录完整候选内容与 `human_score_summary`，人工评分待填写。
- 端到端演示脚本（服务启动后）：
  ```bash
  cd F:\little-sproutackend
  .venv\Scripts\python.exe -m scripts.demo_flow --base-url http://127.0.0.1:8000
  ```
- 双轨评测：`.venv\Scripts\python.exe -m evals.runner --layer fast`（或 `slow`）；报告读取 `backend/evals/reports/`。
- Docker 单容器（配置已提供，本机未安装 Docker 未实测）：
  ```bash
  # 项目根目录 F:\little-sprout
  JWT_SECRET="dev-only-change-me-to-a-long-random-string-32bytes" docker compose up --build
  ```
- 演示 runbook、已验证事实与简历材料见 [docs/Resume-Demo-v0.1.md](docs/Resume-Demo-v0.1.md)；默认 mock 不调用真实 DeepSeek，`content/` 模板与规则为演示草稿，**待教研复核**。

## 文档

- [交接文档](HANDOFF.md)
- [技术架构 v0.1](docs/Architecture-v0.1.md)
- [内容模型与主题-年龄矩阵 v0.1](docs/Content-Model-v0.1.md)
- [PRD v0.2（当前细化版）](docs/PRD-v0.2.md)
- [PRD v0.1（初稿，保留）](docs/PRD-v0.1.md)
- [伦理与威胁模型 v0.1](docs/Ethics-Threat-Model-v0.1.md)
- [幼儿活动安全规则 v0.1](docs/Safety-Rules-v0.1.md)
- [10 个示例活动主题 v0.1](docs/Activity-Themes-v0.1.md)
- [P0 安全验收用例 v0.1](docs/P0-Acceptance-Cases-v0.1.md)
- [ADR-0005 管理端资源库与 content/ 单一真源边界](docs/adr/0005-admin-resource-library.md)
- [演示截图（浏览器 E2E）](docs/screenshots/)
- [个人简历草稿](docs/Resume.md)

## 当前核心边界

- AI 服务教师和家长，不向幼儿开放独立账号或自由聊天。
- 活动内容必须经过确定性安全规则审核和教师确认。
- 不做考试、排名、错题本、儿童画像或发展诊断。
- 不采集真实幼儿敏感个人信息。
- 管理端资源库独立存储于 `resources` 表，不接入生成检索、不修改 `content/`；安全规则、审计、已确认活动与家长反馈只读保护。

## 参考资料

- 教育部《3–6 岁儿童学习与发展指南》（教基二〔2012〕4 号）
- 教育部《幼儿园保育教育质量评估指南》（教基〔2022〕1 号）
- 教育部《幼儿园工作规程》
- 国家卫健委《防控儿童青少年近视核心知识十条》（2023）
