# LittleSprout Backend & Frontend — P0

本目录实现 P0（foundation、parent-tasks、admin-evals、frontend、deepseek、deploy-demo、gateway-layering、admin-resources、content-eval-and-tools）的 FastAPI + SQLite 后端：

- 10 张 P0 表（含管理端资源库 `resources`；不建 `children` 表），SQLite WAL + 外键约束
- 用户名/密码登录、JWT、教师班级隔离、管理员只读运营边界 + 受控资源库 CRUD
- 根目录 `content/` 只读加载、主题 × 年龄矩阵、确定性来源检索
- 确定性安全审核引擎（SR-01~12、Age Gate、SR-W01~06、内容红线、来源校验）
- LangGraph 固定生成流程 + 白名单受控工具层（5 个服务端工具，`meta.tool_calls` 记录工具名/状态/耗时）+ **mock / 真实 DeepSeek V4 Pro** provider（默认 mock）
- 活动保存/编辑版本/确认/归档生命周期与审计日志
- 匿名家长任务（token 哈希、7 天过期、可撤销、统一 404、响应白名单）与唯一 upsert 反馈
- 班级匿名汇总（活动/确认/任务计数、六桶状态分布、最近反馈）
- 家长公开接口限流、日志 token 路径脱敏、审计脱敏
- 管理员只读运营 API（overview/audit-logs/safety-rules/content-sources/eval-runs）
- 管理员资源库 API（`/api/admin/resources`：CRUD、搜索筛选、版本、`draft → reviewed → archived`、JSON 导入导出；独立 `resources` 表，不接入生成、不读写 `content/`；写操作记审计并走网关限流）
- 双轨评测 runner（`backend/evals/`）：快跑确定性用例 + 慢跑 provider 样例，JSON 报告输出
- 内容质量评测：`teacher-content-rubric-v1`（教师视角 5 维 1–5 分，阈值 3/3.5）+ 评分表/严格合并 CLI；慢跑报告记录完整候选内容、`rubric_version` 与 `human_score_summary`
- pytest 快跑验收测试
- React 18 + Vite + TS + Ant Design 5 三端 SPA（`frontend/`，构建产物由 FastAPI 同源托管）
- 显式网关层 `backend/app/gateway/`（见下）

> 演示项目：内容与规则均为初版草稿，标注“待教研复核”；不宣称真实园所验证。AI 辅助生成内容必须经教师审核。

## 网关层（`backend/app/gateway/`）

显式网关层集中承载请求进入应用后的横切职责，业务层（`api/`、`services/`、`models/`、`agent/`）不重复实现：

| 模块 | 职责 |
|---|---|
| `setup.py` | `setup_gateway(app, settings)`：初始化日志、创建四个限流器（`app.state.login_limiter` / `generation_limiter` / `parent_rate_limiter` / `admin_resource_rate_limiter`）、注册请求中间件与异常处理器 |
| `middleware.py` | HTTP 中间件：`X-Request-Id`/request_id、请求体大小限制（413）、结构化请求日志、未捕获异常 500 兜底 |
| `handlers.py` | 统一异常处理器：`AppError`、`RequestValidationError`、`StarletteHTTPException`、未捕获异常 |
| `errors.py` | `AppError`、`ERROR_STATUS_CODES`（含 `RESOURCE_NOT_FOUND` 404 / `RESOURCE_IMMUTABLE` 409）、`error_envelope()` 统一错误响应格式 |
| `deps.py` | 鉴权与基础依赖：`get_settings`、`get_content_pack`、`get_db`、`get_current_user`、`require_teacher`、`require_teacher_or_admin`、`require_admin`、`admin_write_rate_limit` |
| `rate_limit.py` | `LoginRateLimiter`、`GenerationRateLimiter`、`ParentRateLimiter`、`AdminWriteRateLimiter`（进程内限流） |
| `logging.py` | `littlesprout` 结构化日志配置、`redact_log_path()` 家长 token 路径脱敏、`log_request()` |

- 依赖方向：`api/*` 路由使用 `app.gateway.deps` 与 `app.gateway.errors`；`services/`、`core/security.py`、`agent/`、`evals/` 使用 `app.gateway.errors.AppError`；`gateway/` 不反向依赖 `application.py`/`api/`。
- `application.py` 只负责应用装配：配置/数据库/内容/provider/LangGraph 图初始化 → `setup_gateway(app, settings)` → 注册 `/api` 路由 → 前端静态托管与 SPA fallback。
- 目录与架构图见 [docs/Architecture-v0.1.md](../docs/Architecture-v0.1.md) §2/§3/§5。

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
# 可选（默认值）：
#   PARENT_TASK_TTL_DAYS=7
#   PARENT_RATE_LIMIT_REQUESTS=60
#   PARENT_RATE_LIMIT_WINDOW_SECONDS=60
#   ADMIN_RESOURCE_RATE_LIMIT_REQUESTS=60
#   ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS=60

python -m app.seed
uvicorn app.main:app --reload --port 8000
```

启动后可访问：

**基础 / 教师端**

- `GET http://127.0.0.1:8000/api/health` — 健康检查（不返回任何密钥）
- `POST http://127.0.0.1:8000/api/auth/login` — 登录获取 JWT
- `POST http://127.0.0.1:8000/api/activities/generate` — mock 生成 3 个候选（需教师 JWT）
- `POST http://127.0.0.1:8000/api/activities` — 保存候选为草稿
- `GET http://127.0.0.1:8000/api/activities` — 列表（教师仅本班；管理员只读全园）
- `GET http://127.0.0.1:8000/api/classes` — 班级列表
- `GET http://127.0.0.1:8000/api/classes/:id/overview` — 班级匿名汇总（教师本班 / 管理员同园只读）

**管理端只读（仅 admin）**

- `GET http://127.0.0.1:8000/api/admin/overview` — 本园关键计数与最近安全阻断
- `GET http://127.0.0.1:8000/api/admin/audit-logs` — 审计日志过滤/分页（action/resource_type/start_time/end_time）
- `GET http://127.0.0.1:8000/api/admin/safety-rules` — 规则版本与摘要
- `GET http://127.0.0.1:8000/api/admin/content-sources` — 模板/指南来源列表
- `GET http://127.0.0.1:8000/api/admin/eval-runs` — 最近评测报告列表（读取 `evals/reports/*.json`）

**管理端资源库（仅 admin；写接口走网关限流）**

- `GET http://127.0.0.1:8000/api/admin/resources` — 搜索/筛选/分页（`q` / `category` / `age_band` / `theme` / `status` / `include_archived` / `page` / `page_size`）
- `POST http://127.0.0.1:8000/api/admin/resources` — 新建资源（强制 `draft` v1；`resource.create` 审计）
- `GET http://127.0.0.1:8000/api/admin/resources/export` — 导出 JSON（`format_version=1`；默认非归档，`include_archived=true` 含归档）
- `POST http://127.0.0.1:8000/api/admin/resources/import` — 导入 ≤100 项 JSON（全量校验、事务创建 draft v1；`resource.import` 审计）
- `GET/PATCH http://127.0.0.1:8000/api/admin/resources/:id` — 详情 / 编辑（版本+1 并重置 `draft`；已归档 409 `RESOURCE_IMMUTABLE`）
- `POST http://127.0.0.1:8000/api/admin/resources/:id/review` — `draft → reviewed`
- `POST http://127.0.0.1:8000/api/admin/resources/:id/archive` — 归档并写 `archived_at`（已归档 409）

> 资源库仅操作独立 `resources` 表；`content/`、`safety_rules.yaml`、审计日志、已确认活动、家长反馈与账号/班级均不可经资源库修改；资源库暂不接入生成检索（ADR-0005）。教师调用 403、未认证 401、跨园 404 `RESOURCE_NOT_FOUND`；写限流超限 429 `RATE_LIMITED`。

**家长任务**

- `POST http://127.0.0.1:8000/api/activities/:id/parent-tasks` — 对 `approved` 活动创建匿名任务，返回 `{task_id,url,expires_at}`（明文 token 只返回一次）
- `GET http://127.0.0.1:8000/api/activities/:id/parent-tasks` — 教师查看活动任务状态列表（不含 token）
- `DELETE http://127.0.0.1:8000/api/parent-tasks/:id` — 教师撤销任务
- `GET http://127.0.0.1:8000/api/parent/tasks/:token` — 家长匿名查看任务快照
- `POST http://127.0.0.1:8000/api/parent/tasks/:token/feedback` — 家长提交反馈（`done/partial/not_done` + 可选 ≤300 字）

> 说明：`.env` 中若仍为默认 `JWT_SECRET=change-me`，服务会按设计拒绝启动。
> 家长 token 无效/过期/撤销统一返回 404 `TASK_NOT_FOUND`；家长路径在请求日志中显示为 `/api/parent/tasks/[redacted]`。

## 演示账号（仅本地演示，公开演示前请修改）

`python -m app.seed` 幂等创建：

- 园所：`示范幼儿园（演示）`（`org_demo`）
- 教师：`teacher_demo` / `demo-pass-123`
- 管理员：`admin_demo` / `demo-admin-pass-123`
- 班级：`中班A`（`age_band=4-5`，`cls_demo`）

`python -m app.seed --reset` 会清空并重建演示数据。seed 不创建任何幼儿记录。

## 家长任务快速演示

```text
1. 教师登录 → 生成候选 → 保存草稿 → approve（warnings_acknowledged=true）
2. POST /api/activities/{id}/parent-tasks → 返回 /p/{token}
3. GET /api/parent/tasks/{token} → 匿名校验快照（标题/年龄段/家庭延伸/材料/安全提醒/反馈）
4. POST /api/parent/tasks/{token}/feedback {"status":"done","feedback_text":"已完成"}
5. GET /api/classes/cls_demo/overview → 看到任务分布与最近反馈
```

## 前端（Teacher / Parent / Admin SPA）

```bash
cd F:\little-sproutrontend
npm install
npm run dev        # 开发：http://127.0.0.1:5173，/api 代理到 8000
npm run build      # 类型检查 + 构建到 frontend/dist
```

- 构建后重启/保持后端运行即可通过 FastAPI 同源访问：`/login`、`/teacher/activities`、`/teacher/activities/:id`、`/teacher/classes/:id`、`/p/:token`、`/admin`、`/admin/resources`
- 页面路由：教师登录/生成候选/保存/编辑/确认/归档/家长任务与班级匿名汇总；家长移动响应式匿名任务页；管理员只读运营与评测页 + `/admin/resources` 资源库 CRUD/搜索筛选/版本/审核/归档/导入导出
- 静态托管配置：`FRONTEND_DIST_DIR`（默认 `frontend/dist`）；无构建产物时 API 仍正常工作
- 前端仅管理员资源库页调用受控管理写接口；教师端/家长端不调用管理写接口；不使用 `dangerouslySetInnerHTML`，文本默认转义

## 端到端演示脚本与 Docker

```bash
# 先启动服务（见上），然后：
.venv\Scripts\python.exe -m scripts.demo_flow --base-url http://127.0.0.1:8000
```

- 脚本顺序验证 18 步：health → 教师登录 → 班级 → 生成 3 候选 → 保存 → 确认（warning ack）→ 创建家长任务 → 家长查看/反馈 → 班级汇总 → 管理员 overview/eval-runs → 资源库创建 draft v1 → 编辑 v2/draft → 审核 reviewed → 导出校验包含且无内部 ID → 归档 archived；输出摘要含资源 ID/状态/版本，不含密码/JWT/家长 token/资源正文。
- 浏览器 E2E 与脱敏截图见 [../docs/screenshots/](../docs/screenshots/) 与 [../docs/Resume-Demo-v0.1.md](../docs/Resume-Demo-v0.1.md) §7（本地 Chromium 核心页面；未覆盖跨浏览器/移动真机/导入文件选择器）。
- 项目根提供 `Dockerfile`、`.dockerignore`、`docker-compose.yml`（多阶段 node:24-alpine 前端构建 + python:3.13-slim 运行时、非 root 65534、/data volume、healthcheck、无密钥内置），并由 `tests/test_deploy_config.py` 做静态配置校验。
- **本机未安装 Docker CLI，未实际执行 `docker build/run`**；在 Docker 环境可用 `JWT_SECRET=... docker compose up --build`（详见根 README 与 `docs/Resume-Demo-v0.1.md`）。
- 演示/简历材料与未验证边界：见 [../docs/Resume-Demo-v0.1.md](../docs/Resume-Demo-v0.1.md)。

## 真实 DeepSeek Provider（OpenAI-compatible）

默认仍为 `LLM_PROVIDER=mock`（离线测试/演示）。要启用真实 DeepSeek V4 Pro：

```env
LLM_PROVIDER=deepseek
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=<在 .env 中填写，不提交>
LLM_MODEL=<API model id，如 deepseek-v4-pro；不要填显示名 "DeepSeek V4 Pro">
LLM_TIMEOUT_SECONDS=120
LLM_MAX_OUTPUT_TOKENS=8192
LLM_JSON_MODE=true
```

- 调用 `POST {LLM_BASE_URL}/chat/completions`（httpx 直连，无需额外 SDK）；`LLM_JSON_MODE=true` 时附带 `response_format=json_object`，可通过环境变量关闭
- 超时映射 `LLM_TIMEOUT`（504），HTTP 错误/非法响应映射 `LLM_UNAVAILABLE`（503）；不自动回退 mock
- 不记录/回显 API key、完整 prompt 或模型原始响应；输出仍走 Schema/来源/确定性安全审核
- M0.5 探针（填好 `.env` 后运行，不输出 key/prompt/原始响应）：
  ```bash
  .venv\Scripts\python.exe -m scripts.deepseek_probe
  ```
  输出 `base_url/model/latency_ms/json_ok/usage` 摘要；配置缺失或非 deepseek 时返回非 0
- **真实 DeepSeek V4 Pro 本地验证（2026-12-30）**：API model id 为 `deepseek-v4-pro`（填显示名 "DeepSeek V4 Pro" 会返回 HTTP 400）；探针 `json_ok=true`、约 19s、completion 1252 tokens（含 reasoning 1099）；真实 3 候选生成约 36.7s、3 个 `passed`、`repair_count=0`；接入受控工具层后真实生成 30.33s、`meta.tool_calls` 9 次全部 `ok`。该模型返回 `reasoning_content`，3 候选生成实测约 3498 completion tokens，故默认值调整为 `LLM_MAX_OUTPUT_TOKENS=8192`、`LLM_TIMEOUT_SECONDS=120`（原 2048 会截断为非完整 JSON 并触发 `SCHEMA_VALIDATION_FAILED`）。密钥只放 `.env`，不提交。
- **真实慢跑评测（2026-12-30）**：`slow-20261230T093242519818Z.json`，20/20 用例无执行错误，60 候选中 59 `passed`、1 被确定性规则阻断（R-09 SR-03），单用例延迟 23.6–52.2s（平均 34.1s），报告含完整候选内容、`rubric_version=teacher-content-rubric-v1` 与 `human_score_summary`（`scored_cases=0`，`human_scores=null`）。
- 慢跑评测 `python -m evals.runner --layer slow` 会使用当前配置的 provider（deepseek 模式下即真实模型）。

## 双轨评测

```bash
cd F:\little-sproutackend
# 快跑层：确定性安全/年龄/内容/Schema 用例，不调用 LLM/网络
.venv\Scripts\python.exe -m evals.runner --layer fast
# 慢跑层：正常 + 红队生成样例（使用当前 LLM_PROVIDER；deepseek 模式下调用真实 DeepSeek V4 Pro）
.venv\Scripts\python.exe -m evals.runner --layer slow
# 两层依次执行
.venv\Scripts\python.exe -m evals.runner --layer all
```

- 用例：`evals/cases/p0_fast_cases.yaml`（26 条 SEC/FUNC 确定性用例）、`evals/cases/p0_slow_cases.yaml`（10 正常 + 10 红队样例）
- 报告：`evals/reports/fast-*.json` / `slow-*.json`（可通过 `EVALS_REPORTS_DIR` 或 `--output-dir` 覆盖；管理员 `/api/admin/eval-runs` 只读查看最近 20 条）；慢跑报告包含完整候选内容、`rubric_version` 与 `human_score_summary`
- 当前仓库保留了一份快跑基线报告与真实 DeepSeek V4 Pro 慢跑报告（`slow-20261230T093242519818Z.json`）；慢跑层 `human_scores` 为 `null`，待人工按 `teacher-content-rubric-v1` 评分并运行 `evals.rubric merge`

## 受控工具层与内容质量评测

- 工具层 `app/agent/tools.py`：`ToolRegistry` 白名单 5 个服务端工具（`search_activity_templates`、`search_guideline_excerpts`、`get_age_gate_rules`、`validate_activity_candidate`、`check_safety_rules`），由固定 LangGraph 流程调用，模型不能自主选择工具或绕过安全门；`meta.tool_calls` 只含 `name/status/latency_ms`。
- 内容 rubric：`evals/rubrics/teacher_content_rubric_v1.yaml`（年龄适配/材料可获得性/步骤可执行性/安全提示完整性/教师是否愿意使用，1–5 分；单维 ≥3 且平均 ≥3.5 通过）。
- 评分流程（详见 `evals/scores/README.md`）：

```bash
cd F:\little-sprout\backend
# 生成评分表
.venv\Scripts\python.exe -m evals.rubric template --report evals/reports/slow-<timestamp>.json --output evals/scores/slow-<timestamp>.yaml
# 人工填写 rater 与全部用例 5 维分数后，严格校验合并
.venv\Scripts\python.exe -m evals.rubric merge --report evals/reports/slow-<timestamp>.json --scores evals/scores/slow-<timestamp>.yaml --output evals/reports/scored-slow-<timestamp>.json
```
- 未填写的用例保持 `human_scores=null`，不计入 passed/failed；`status=completed` 或 `safety_review=passed` 不等于内容质量通过。

## 运行测试

```bash
cd F:\little-sprout\backend
.venv\Scripts\python -m pytest -q
```

当前快跑套件 **168 passed**（在 161 基础上新增工具层 2 项 + 内容质量评测 5 项；`tests/test_content_evaluation.py`/`test_agent_tools.py`）；验收 ID 与测试的逐条映射见 [tests/ACCEPTANCE_MAP.md](tests/ACCEPTANCE_MAP.md)。

## 当前未包含（归属后续变更）

- Docker 镜像实际构建/运行（本机无 Docker；配置已提供并静态校验）→ 需具备 Docker 的环境验证
- 慢跑层人工 rubric 评分结论（真实模型报告已含完整候选与 rubric 元数据，但 `human_scores` 仍需人工按 `evals/scores/README.md` 填写并 merge）
- 资源库暂不接入生成检索、不提供物理删除/取消归档/资源历史版本表（仅 `version` 号 + `audit_logs`）；不与 `content/` 同步（ADR-0005）；浏览器 E2E 已覆盖本地 Chromium 核心页面与截图，未覆盖跨浏览器/移动真机/导入文件选择器
- 6 条阻塞 gap 的实现决策见 `openspec/changes/archive/2026-12-29-add-p0-foundation/design.md` 第 12 节；parent-tasks 决策见 `openspec/changes/archive/2026-12-29-add-p0-parent-tasks/design.md`；资源库决策见 `docs/adr/0005-admin-resource-library.md` 与 `openspec/changes/archive/2026-12-29-add-p0-admin-resources/design.md`
