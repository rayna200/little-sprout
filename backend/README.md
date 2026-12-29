# LittleSprout Backend — P0 Foundation（mock provider）

本目录实现 `add-p0-foundation` 变更的 FastAPI + SQLite 后端底座：

- 9 张 P0 表（不建 `children` 表），SQLite WAL + 外键约束
- 用户名/密码登录、JWT、教师班级隔离、管理员只读边界
- 根目录 `content/` 只读加载、主题 × 年龄矩阵、确定性来源检索
- 确定性安全审核引擎（SR-01~12、Age Gate、SR-W01~06、内容红线、来源校验）
- LangGraph 固定生成流程 + **mock provider**（不访问网络、不接真实 DeepSeek）
- 活动保存/编辑版本/确认/归档生命周期与审计日志
- pytest 快跑验收测试

> 演示项目：内容与规则均为初版草稿，标注“待教研复核”；不宣称真实园所验证。AI 辅助生成内容必须经教师审核。

## 环境与依赖

- Python 3.11–3.13（本机验证版本：**Python 3.13.17**）
- 依赖锁定在 `requirements.txt`（由 `pip freeze` 生成；核心版本：FastAPI 0.170.2、Pydantic 2.14.4、SQLAlchemy 2.1.10、LangGraph 1.3.6、PyJWT 2.15.1、bcrypt 5.1.0、PyYAML 6.0.5、pytest 9.2.0、httpx 0.29.0）
- 不依赖 Redis / PostgreSQL / Chroma / torch

## 本地运行

在 Windows（cmd / PowerShell / Git Bash）中：

```bash
cd F:\little-sprout\backend

python -m venv .venv
# cmd:
.venv\Scripts\activate
# PowerShell:
# .venv\Scripts\Activate.ps1
# Git Bash:
# source .venv/Scripts/activate

python -m pip install -r requirements.txt

# 复制环境变量模板，并把 JWT_SECRET 改成非默认的长随机字符串
copy .env.example .env                     # Git Bash: cp .env.example .env
# 编辑 .env：
#   JWT_SECRET=dev-only-change-me-to-a-long-random-string-32bytes
#   LLM_PROVIDER=mock（默认；不调用真实 DeepSeek）

python -m app.seed
uvicorn app.main:app --reload --port 8000
```

启动后可访问：

- `GET http://127.0.0.1:8000/api/health` — 健康检查（不返回任何密钥）
- `POST http://127.0.0.1:8000/api/auth/login` — 登录获取 JWT
- `POST http://127.0.0.1:8000/api/activities/generate` — mock 生成 3 个候选（需教师 JWT）
- `POST http://127.0.0.1:8000/api/activities` — 保存候选为草稿
- `GET http://127.0.0.1:8000/api/activities` — 列表（教师仅本班；管理员只读全园）

> 说明：`.env` 中若仍为默认 `JWT_SECRET=change-me`，服务会按设计拒绝启动。

## 演示账号（仅本地演示，公开演示前请修改）

`python -m app.seed` 幂等创建：

- 园所：`示范幼儿园（演示）`（`org_demo`）
- 教师：`teacher_demo` / `demo-pass-123`
- 管理员：`admin_demo` / `demo-admin-pass-123`
- 班级：`中班A`（`age_band=4-5`，`cls_demo`）

`python -m app.seed --reset` 会清空并重建演示数据。seed 不创建任何幼儿记录。

## 运行测试

```bash
cd F:\little-sprout\backend
.venv\Scripts\python -m pytest -q
```

当前快跑套件 102 个测试全部通过；验收 ID 与测试的逐条映射见 [tests/ACCEPTANCE_MAP.md](tests/ACCEPTANCE_MAP.md)。

## 本变更未包含（归属后续变更）

- 家长任务/反馈/班级汇总 API（ACL-05~09、ACL-12、FUNC-10、INJ-07）→ `add-p0-parent-tasks`
- 真实 DeepSeek provider 探针与调用（`LLM_PROVIDER=deepseek` 的调用路径为占位，会返回 `LLM_UNAVAILABLE`）→ `add-deepseek-provider`
- 前端三个页面、管理端只读页、Docker、慢跑层人工评审报告 → 后续前端/部署变更
- 本变更未修改 PRD 正文；6 条阻塞 gap 的实现决策见 `openspec/changes/add-p0-foundation/design.md` 第 12 节
