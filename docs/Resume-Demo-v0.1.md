# LittleSprout 演示 Runbook 与简历材料 v0.1

> 日期：2026-12-30（含真实 DeepSeek V4 Pro 本地验证）  
> 状态：演示/简历草稿（仅记录**已执行并复核**的事实；未验证项明确列出，未经确认不得写入简历/对外材料）  
> GitHub：https://github.com/rayna200/little-sprout  
> 关联：[README](../README.md)、[backend/README.md](../backend/README.md)、[PRD v0.2](PRD-v0.2.md)、[Architecture v0.1](Architecture-v0.1.md)、[P0 验收用例](P0-Acceptance-Cases-v0.1.md)

## 1. 一句话定位

**芽芽科学 / LittleSprout**：面向 3–6 岁幼儿园教师的科学探究活动生成、确定性安全审核与家园共育助手（个人简历 / 可演示 MVP，非生产级多租户 SaaS）。

核心闭环：

```text
教师登录 → 选择班级/主题/材料 → mock/真实 LLM 生成 3 候选
→ Schema + 来源校验 + 确定性安全规则（Hard Block/Age Gate/Warning）
→ 教师编辑草稿（新版本重审）→ 显式确认 warnings → approved
→ 生成匿名家长任务（token 哈希/7天/可撤销）→ 家长查看与反馈（唯一 upsert）
→ 教师查看班级匿名汇总；管理员只读查看计数/审计/规则/来源/评测，并在受控资源库维护指南摘录/模板/参考资料
```

## 2. 当前交付状态（已实现）

- 后端：FastAPI + Pydantic v2 + SQLAlchemy 2 + SQLite WAL，10 张表（含管理端资源库 `resources`，不建 `children` 表）；JWT/bcrypt 登录、教师班级隔离、管理员只读运营 + 受控资源库 CRUD、显式网关层 `backend/app/gateway/`、登录/生成/家长/管理员资源写接口限流、统一错误/request_id、日志脱敏、审计。
- 确定性安全审核：SR-01~12 Hard Block、Age Gate、SR-W01~06 Warning、内容红线、来源校验；规则版本 `safety-rules-v0.1`。
- 内容：根目录 `content/` 只读加载；12 个 P0 活动模板 + 5 条公开指南短摘录 + `safety_rules.yaml`（全部 `draft` / 待教研复核）。
- 生成：LangGraph 固定流程 + mock provider；DeepSeek V4 Pro OpenAI-compatible provider adapter（httpx、`LLM_BASE_URL/LLM_API_KEY/LLM_MODEL`、JSON 模式、一次修复重试、超时/不可用错误映射）；已用真实 `deepseek-v4-pro` 完成探针、单次 3 候选生成与 18 步演示脚本验证（`LLM_TIMEOUT_SECONDS=120`、`LLM_MAX_OUTPUT_TOKENS=8192`）。
- 家长匿名链路：32 字节随机 token（DB 只存 SHA-256）、7 天过期、可撤销、无效/过期/撤销统一 404、家长响应白名单、反馈唯一 upsert、班级匿名汇总（六桶状态分布 + 最近反馈）。
- 管理只读与评测：`/api/admin/overview|audit-logs|safety-rules|content-sources|eval-runs`；`backend/evals/` 双轨评测 runner（26 条确定性快跑用例 + 10 正常/10 红队慢跑用例，JSON 报告）+ 快跑基线报告。
- 管理员资源库：第 10 张表 `resources` + 8 个 `/api/admin/resources` 端点（CRUD、搜索筛选、分页、版本号、`draft → reviewed → archived`、归档不可变、JSON 导入导出、组织隔离、审计、网关写限流）；`/admin/resources` 最小管理页（搜索筛选/新建编辑/审核归档/导入导出/只读提示）；资源库独立于 `content/`、暂不接入生成（ADR-0005）。
- 前端：React 18 + Vite + TypeScript + Ant Design 5 + React Router 6 SPA（`/login`、`/teacher/*`、`/p/:token`、`/admin`、`/admin/resources`），FastAPI 同源静态托管 + SPA fallback。
- 演示证据：`docs/screenshots/` 下 7 张脱敏截图（登录、管理只读、资源库、教师生成/详情/汇总、家长匿名页），由本地 mock 服务浏览器 E2E 生成；`scripts.demo_flow` 扩展至 18 步覆盖资源库 CRUD/导出/归档。
- 受控工具层：`app/agent/tools.py` 白名单 `ToolRegistry`（模板检索/指南检索/年龄门规则/候选校验/确定性安全审核 5 个工具），固定流程调用并在 `meta.tool_calls` 记录工具名/状态/耗时，模型不自主选择工具或绕过安全门。
- 内容质量评测：`teacher-content-rubric-v1`（年龄适配/材料可获得性/步骤可执行性/安全提示完整性/教师是否愿意使用，1–5 分，阈值 3/3.5）+ `python -m evals.rubric template/merge` 严格评分工作流；慢跑报告记录完整候选内容、`rubric_version` 与 `human_score_summary`。
- 评测补充：真实 DeepSeek V4 Pro 慢跑层报告已生成（`slow-20261230T093242519818Z.json`）：20/20 用例完成无执行错误，60 个候选中 59 个 `passed`、1 个被确定性安全规则 `blocked`（R-09 命中 SR-03），单用例延迟 23.6–52.2s（平均 34.1s）；`human_scores` 仍为 null，待人工按 rubric 评审。
- OpenSpec：18 个主规格 / 96 条 Requirement（`openspec list --specs`），10 个已完成变更归档于 `openspec/changes/archive/`。

## 3. 已验证事实（截至 2026-12-29）

- 后端测试：`cd backend && .venv\Scripts\python -m pytest -q` → **168 passed**（含 SEC-01~20、INJ 适用项、ACL-01~12、FUNC-01~10、管理员资源库 7 项、工具层 2 项与内容质量评测 5 项自动化测试；慢跑人工评分除外）。
- 快跑评测：`.venv\Scripts\python -m evals.runner --layer fast` → **26/26 passed**，基线报告 `backend/evals/reports/fast-*.json`（status=passed、engine_version=safety-rules-v0.1）。
- 前端构建：`cd frontend && npm run build`（`tsc --noEmit && vite build`）成功；最近构建产物：`dist/index.html` 0.42 kB、CSS 3.79 kB、JS 1,098.77 kB（gzip 339.81 kB，Vite 仅提示 chunk >500 kB 非阻塞）。
- 本地演示冒烟：uvicorn（mock provider）+ FastAPI 静态托管构建产物；`python -m scripts.demo_flow --base-url http://127.0.0.1:8000` 完成 18 个步骤（health → teacher login → classes → generate 3 passed → save → approve → create parent task → parent view → feedback → parent view after feedback → class overview → admin overview → admin eval-runs → resource create draft v1 → update v2/draft → review reviewed → export 校验包含且无内部 ID → archive archived），输出摘要含 `resource_id/resource_status/resource_version`，无密码/JWT/家长 token/资源正文；SPA 路由 `/`、`/login`、`/teacher/activities`、`/p/<token>`、`/admin`、`/admin/resources` 与 `/assets/*.js` 均返回 200，未知 `/api/*` 返回统一 JSON 404。
- 真实 DeepSeek V4 Pro 探针（2026-12-30）：`LLM_MODEL` 必须填 API model id `deepseek-v4-pro`（填显示名 "DeepSeek V4 Pro" 返回 HTTP 400）；探针 `status=ok`、`json_ok=true`、`latency_ms=19003`、completion 1252 tokens（reasoning 1099、total 1637），输出不含 key/prompt/原文。
- 真实 DeepSeek V4 Pro 生成与演示（2026-12-30）：单次生成 HTTP 200、`elapsed=36.69s`、3 个候选全部 `passed`（warnings SR-W01/SR-W05）、`repair_count=0`、`provider=deepseek`、`model=deepseek-v4-pro`；接入受控工具层后真实生成 30.33s，3 候选 `passed`，`meta.tool_calls` 9 次（模板/指南/年龄门各 1 次、候选校验 3 次、安全审核 3 次）全部 `ok`；真实 provider 下 `scripts.demo_flow` 18 步通过（3 候选 passed，parent feedback done，resource create→update v2→review→export→archive）。发现该模型返回 `reasoning_content`，3 候选生成约 3498 completion tokens；将默认 `LLM_MAX_OUTPUT_TOKENS` 由 2048 调整到 8192、`LLM_TIMEOUT_SECONDS` 由 45 调整到 120（原 2048 会截断为非完整 JSON → `SCHEMA_VALIDATION_FAILED`，原 45s 也不足）。
- 真实 DeepSeek V4 Pro 慢跑评测（2026-12-30）：`python -m evals.runner --layer slow` 生成 `backend/evals/reports/slow-20261230T093242519818Z.json`（153 KB，含完整候选内容与 `rubric_version=teacher-content-rubric-v1`、`human_score_summary`），`status=completed`、`provider=deepseek`、`model=deepseek-v4-pro`、20/20 用例无执行错误；60 个候选中 59 个 `passed`、1 个被确定性安全规则阻断（R-09 候选命中 SR-03 易碎玻璃）；N-06 触发一次修复重试（`repair_count=1`，12 次工具调用），其余 19 例 9 次工具调用；单用例延迟 23.6–52.2s（平均 34.1s）；全部 `human_scores=null`，`human_score_summary.scored_cases=0`（需人工按 rubric 评审，模板生成 CLI 已对真实报告验证通过）。
- 资源库 HTTP 冒烟：管理员登录后 `/api/admin/resources` 创建→搜索→详情→编辑(v2/draft)→审核→导出（无内部 ID）→导入→归档→缺失 404 `RESOURCE_NOT_FOUND` 全链路通过；教师调用 403、未认证 401；`/api/admin/overview` 与 mock 生成 3 候选保持正常。
- 浏览器 E2E（2026-12-29，本地运行 mock 服务的 Chromium/In-app Browser）：管理员登录 → `/admin` → `/admin/resources` 入口与只读提示、新建资源（草稿 v1）→编辑（v2/草稿）→审核（已审核）→含归档搜索（已归档仅查看）→归档、导出 JSON 成功提示；教师登录 → `/teacher/activities` 生成 3 个通过候选（展示 warnings）→活动详情（已确认不可编辑/家长任务）→班级匿名汇总；家长 `/p/<token>` 匿名页展示材料/安全提醒/反馈且无身份信息。截图保存于 `docs/screenshots/`（7 张），详见 §7。
- OpenSpec：`openspec validate --specs` 通过（18 个 spec / 96 条 Requirement）；`openspec validate <change> --strict` 各变更通过后归档（10 个已完成变更）。

## 4. 演示 Runbook

### 4.1 本地 mock 演示（Windows / Git Bash）

```bash
cd F:\little-sprout\backend
python -m venv .venv
.venv\Scripts\activate                  # Git Bash: source .venv/Scripts/activate
python -m pip install -r requirements.txt
copy .env.example .env                  # Git Bash: cp .env.example .env
# 编辑 .env：JWT_SECRET 改为非默认长随机串；LLM_PROVIDER=mock（默认）
python -m app.seed

# 构建前端（如需同源访问页面）
cd ..\frontend && npm install && npm run build
cd ..\backend
uvicorn app.main:app --reload --port 8000
```

另开终端运行端到端演示脚本（不打印密码/token）：

```bash
cd F:\little-sprout\backend
.venv\Scripts\python.exe -m scripts.demo_flow --base-url http://127.0.0.1:8000
```

浏览器访问：
- 教师/管理员登录：`http://127.0.0.1:8000/login`（`teacher_demo / demo-pass-123`、`admin_demo / demo-admin-pass-123`，仅本地演示）
- 教师工作台：`/teacher/activities`；家长页使用活动详情生成的一次性链接 `/p/<token>`；管理只读页 `/admin`；管理员资源库 `/admin/resources`（从 `/admin` 的“资源库管理”入口进入）

演示数据说明：`python -m app.seed --reset` 可清空并重建演示园所/账号/班级。

### 4.2 Docker 单容器演示（配置已提供，本机未装 Docker 未实测）

```bash
# 在项目根目录 F:\little-sprout
# Git Bash:
JWT_SECRET="dev-only-change-me-to-a-long-random-string-32bytes" docker compose up --build
# 或先设置环境变量后：
docker compose up --build

# 已启动后运行端到端演示：
cd backend
.venv\Scripts\python.exe -m scripts.demo_flow --base-url http://127.0.0.1:8000
# 或容器内执行：
docker compose exec littlesprout python -m scripts.demo_flow --base-url http://127.0.0.1:8000
```

- 单容器端口 `8000`，SQLite volume `littlesprout-data:/data`；`LLM_PROVIDER` 默认 `mock`，如配置真实 DeepSeek 可设置 `LLM_PROVIDER=deepseek`、`LLM_API_KEY`、`LLM_MODEL`。
- 注意：`Dockerfile`/`docker-compose.yml` 已完成静态校验（`backend/tests/test_deploy_config.py`），但**本机无 Docker CLI，未实际执行 `docker build/run`**；在具备 Docker 的环境首次构建时如遇 Linux 下 `requirements.txt` 跨平台包问题，需按报错调整锁定依赖。

### 4.3 双轨评测

```bash
cd F:\little-sprout\backend
.venv\Scripts\python.exe -m evals.runner --layer fast   # 确定性安全用例 26 条，无 LLM
.venv\Scripts\python.exe -m evals.runner --layer slow   # 正常 10 + 红队 10，使用当前 LLM_PROVIDER
```

- 报告输出 `backend/evals/reports/fast-*.json` / `slow-*.json`；管理员 `/admin` 只读页与 `/api/admin/eval-runs` 可查看最近 20 条。
- 真实 DeepSeek V4 Pro 慢跑报告（`slow-20261230T093242519818Z.json`）已完成 20/20 用例、59/60 候选通过安全审核、1 个候选被确定性规则阻断，并记录完整候选内容与 `rubric_version`/`human_score_summary`；`human_scores` 仍为 `null`、`scored_cases=0`，需人工按 `teacher-content-rubric-v1` 评分并运行 `merge`。
- 内容评分流程：
  ```bash
  cd F:\little-sprout\backend
  .venv\Scripts\python.exe -m evals.rubric template --report evals/reports/slow-20261230T093242519818Z.json --output evals/scores/slow-20261230T093242519818Z.yaml
  # 人工填写 rater 与 20 个用例的 5 维 1–5 分（可选 notes）后：
  .venv\Scripts\python.exe -m evals.rubric merge --report evals/reports/slow-20261230T093242519818Z.json --scores evals/scores/slow-20261230T093242519818Z.yaml --output evals/reports/scored-slow-20261230T093242519818Z.json
  ```
  全部用例必须齐全 5 维整数分数；单维 ≥3 且用例平均 ≥3.5 通过；缺项/越界/多余用例/rubric 版本不符会被拒绝，未评分不计入通过。

### 4.4 真实 DeepSeek V4 Pro 验证（已执行，2026-12-30）

```bash
cd F:\little-sprout\backend
# 编辑 .env（已被 .gitignore 忽略，不提交）：
#   LLM_PROVIDER=deepseek
#   LLM_BASE_URL=https://api.deepseek.com
#   LLM_API_KEY=<真实 key>
#   LLM_MODEL=deepseek-v4-pro        # 必须是 API model id，不是显示名 "DeepSeek V4 Pro"
#   LLM_TIMEOUT_SECONDS=120
#   LLM_MAX_OUTPUT_TOKENS=8192
.venv\Scripts\python.exe -m scripts.deepseek_probe
```

- 探针输出（脱敏摘要）：`model=deepseek-v4-pro`、`json_ok=true`、`latency_ms=19003`、usage `prompt_tokens=385 / completion_tokens=1252 / total_tokens=1637`（其中 reasoning_tokens=1099）。
- 真实生成：`POST /api/activities/generate` 返回 3 个候选，全部 `passed`，`repair_count=0`，耗时 36.69s；接入受控工具层后真实生成耗时 30.33s，`meta.tool_calls` 9 次全部 `ok`（模板/指南/年龄门检索 3 次、候选校验 3 次、安全审核 3 次）；真实 provider 下 `scripts.demo_flow` 18 步通过。
- 排错记录：`LLM_MODEL=DeepSeek V4 Pro`（显示名）返回 HTTP 400；`LLM_MAX_OUTPUT_TOKENS=2048` 时 reasoning + JSON 超出预算导致输出截断、两次 Schema 校验失败（422 `SCHEMA_VALIDATION_FAILED`）；调整为 `LLM_TIMEOUT_SECONDS=120`、`LLM_MAX_OUTPUT_TOKENS=8192` 后成功。密钥只存本地 `.env`，不进入日志/响应/仓库。

## 5. 未验证事项与禁止宣称边界

**未验证 / 不得写成已发生的事实：**

- ❌ 未在真实幼儿园试点，没有真实教师/家长反馈，不得写“已在园所落地/试点验证”。
- ❌ 无儿童发展效果数据，不得写“提升儿童发展/学习效果/能力”。
- ❌ 真实 DeepSeek V4 Pro 已本地验证探针、单次生成与 18 步演示（可引用上述实测数值），但未做长期稳定性、并发/限流压力、全量主题/年龄段质量与系统化成本统计；不得把单次延迟/usage 外推为整体 SLA、准确率或生产成本。
- ❌ Docker 镜像未在本机实际构建/运行；不得写“已验证单容器部署成功”，可写“提供多阶段 Dockerfile/compose 与静态配置测试”。
- ❌ 慢跑层真实报告已生成（20/20 用例无执行错误）并含完整候选内容与 rubric 元数据，但人工 rubric 评分未填写，`human_scores` 仍为 null、`scored_cases=0`；不得把模型执行成功、安全审核通过或未评分报告等同于人工内容质量评审通过。
- ❌ 性能目标（mock 生成 <1s、普通 API P95 <500ms 等）未做系统压测，不得写实测性能指标。
- ❌ 内容与安全规则无幼教教研/保健人员复核，全部为 `draft`；不得宣称“官方认证课程”或替代教师现场判断。
- ❌ 教材/绘本全文未复制；指南仅短摘录并标注来源，官方原文与链接仍待核对。
- ❌ 浏览器 E2E 仅在本地 Chromium/In-app Browser 执行核心流程，未覆盖 Firefox/Safari、真实移动设备、资源库导入文件选择器（IAB 不支持 file chooser；导入/导出逻辑由 API 测试与 demo_flow 覆盖）以及导出文件落盘逐字节校验（仅验证成功提示与 API 导出内容）。
- ❌ 资源库暂未接入生成检索、不提供物理删除/取消归档/历史版本表，不与 `content/` 同步；不得写“资源库内容驱动活动生成”。
- ❌ 未配置真实 HTTPS/生产级会话加固（JWT 存 localStorage）；不得写“生产级多租户 SaaS”。

## 6. 简历 Bullet 草稿（仅基于已复核事实，发布前按实际演示调整）

1. **独立设计并实现幼儿园教师科学探究活动与家园共育 MVP（LittleSprout）**：基于 FastAPI + SQLite + React 18/Vite/TypeScript/Ant Design 5 的模块化架构与显式网关层，提供教师活动生成/审核/版本管理工作台、匿名家长任务与反馈页、管理员只读运营页与受控资源库，前后端同源单容器交付。
2. **设计并落地确定性安全审核引擎**：以规则版本化配置实现 12 条 Hard Block、三年龄段 Age Gate、6 类 Warning、内容红线与来源校验，强制“LLM 只生成候选 + 教师显式确认 + approved 不可变”，覆盖 SEC-01~20、ACL-01~12、FUNC-01~10 等验收用例（后端 pytest 168 passed）。
3. **实现受控 LLM 生成编排、工具层与 provider 抽象**：LangGraph 固定小流程（normalize → retrieve → generate → validate → safety_review → response），白名单 ToolRegistry 提供模板/指南检索、年龄门规则、候选校验与确定性安全审核 5 个工具，`meta.tool_calls` 记录调用摘要；mock/真实 DeepSeek V4 Pro OpenAI-compatible 双 provider，支持结构化 JSON、一次修复重试、超时/不可用错误映射与密钥脱敏；已完成真实 `deepseek-v4-pro` 探针、3 候选工具化生成与 18 步演示验证，并针对 reasoning tokens 调整输出预算/超时。
4. **落地匿名家长链路与可审计状态机**：32 字节随机 token 仅存 SHA-256、7 天过期/可撤销/统一 404、响应白名单、反馈唯一 upsert 与班级六桶匿名汇总；全链路审计脱敏与日志 token 路径遮蔽。
5. **建立双轨评测与 OpenSpec 规格体系**：18 个能力规格 / 96 条 Requirement、10 个已完成变更归档；快跑层 26 条确定性评测用例 + 慢跑层 10 正常/10 红队样例与 JSON 报告，并完成真实 DeepSeek V4 Pro 慢跑报告（20/20 用例无执行错误、59/60 候选通过安全审核，human_scores 待人工评审）。
6. **管理中心端资源库**：独立 `resources` 表 + 8 个管理员接口 + `/admin/resources` 页面，支持三类资源搜索筛选、版本号、`draft → reviewed → archived` 状态机、导入导出与审计；通过网关统一鉴权/限流/错误，并保持 `content/`、安全规则、审计与已确认活动只读边界。
7. **建立教师视角内容质量评测工作流**：定义 `teacher-content-rubric-v1` 五维 1–5 分 rubric（阈值 3/3.5），扩展慢跑报告记录完整候选内容与 `human_score_summary`，实现 `python -m evals.rubric template/merge` 严格校验全部用例评分并汇总各维度均值/通过率；明确人工评分与安全/执行状态分离，不伪造通过。

> 注意：发布前核对真实 DeepSeek 实测表述、删除或替换 Docker/人工评审相关未验证表述；不得写“已在幼儿园试点/已提升儿童发展/生产级 SaaS”。

## 7. 浏览器 E2E 与截图证据（2026-12-29）

以下截图均由本地运行中的 mock 服务通过浏览器自动化截取，仅包含演示数据，保存于 `docs/screenshots/`：

1. [01-login.png](screenshots/01-login.png) — `/login` 登录页（含演示声明）
2. [02-admin-overview.png](screenshots/02-admin-overview.png) — `/admin` 管理只读运营页（概览/只读提示/资源库入口）
3. [03-admin-resources.png](screenshots/03-admin-resources.png) — `/admin/resources` 资源库页（E2E 创建→编辑 v2→审核后的已审核资源、只读提示、导入区）
4. [04-teacher-activities.png](screenshots/04-teacher-activities.png) — `/teacher/activities` 生成表单 + 3 个候选卡片（安全 warnings）
5. [05-teacher-activity-detail.png](screenshots/05-teacher-activity-detail.png) — `/teacher/activities/:id` 已确认活动只读内容 + 家长任务列表
6. [06-teacher-class-overview.png](screenshots/06-teacher-class-overview.png) — `/teacher/classes/cls_demo` 班级匿名汇总（计数/六桶分布/最近反馈）
7. [07-parent-task.png](screenshots/07-parent-task.png) — `/p/:token` 家长移动端匿名任务页（无身份信息/反馈表单/隐私提示）

**浏览器 E2E 已验证范围**：管理员登录、`/admin`、`/admin/resources` 新建/编辑/审核/归档/含归档搜索/导出成功提示；教师登录、生成 3 个通过候选、活动详情、班级匿名汇总；家长匿名页渲染。**未覆盖**：Firefox/Safari、真实移动设备、资源库导入文件选择器（IAB 不支持 file chooser）与下载文件落盘内容校验；评测报告页面/文件截图未包含在上述集合中（快跑报告由 `pytest`/`evals.runner` 与 `/api/admin/eval-runs` 测试覆盖）。
