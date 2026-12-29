# Design

## Context

当前后端已有教师端活动生命周期、匿名家长任务/反馈/班级汇总、审计日志（`audit_logs`）、内容包与安全规则引擎；`add-p0-foundation` 与 `add-p0-parent-tasks` 已归档，主 specs 8 个 capability 均已落地。缺口是 PRD M7 的管理端只读运营 API 与 PRD §9 / Architecture §3 的 `backend/evals/` 双轨评测链路；本设计以最小实现补齐这两块，并为后续前端管理只读页提供 JSON 数据。

## Goals / Non-Goals

**Goals:**

- 新增仅管理员可访问的只读 API：overview、audit-logs、safety-rules、content-sources、eval-runs；全部服务端组织隔离、无写接口、无密钥/敏感信息。
- 建立 `backend/evals/`：确定性快跑层 runner + 用例、provider 驱动的慢跑层 runner + 用例、统一 JSON 报告格式与目录、可提交的快跑基线报告。
- 管理端 `eval-runs` 安全读取 `evals/reports/*.json`，跳过损坏文件，不暴露文件路径。
- 自动化测试覆盖权限、过滤/分页、组织隔离、报告读取/损坏处理、runner 通过/失败/provider 不可用路径。

**Non-Goals:**

- 不实现管理端前端页面（下一前端变更）。
- 不实现真实 DeepSeek provider 与真实 API 探针（下一 `add-deepseek-provider` 变更；本变更慢跑层使用注入 provider 测试，CLI 走当前 `create_provider` 配置）。
- 不修改 `safety_rules.yaml`/模板内容，不新增数据库表或修改 9 表结构，不做评测结果入库（P0 文件报告）。

## Decisions

### 1. 管理员鉴权与路由

- 在 `api/deps.py` 增加 `require_admin`（基于 `get_current_user`，非 `admin` 返回 403 `FORBIDDEN`）。
- 新增 `api/admin.py`（prefix `/api/admin`），所有端点挂 `Depends(require_admin)`，无任何 POST/PUT/PATCH/DELETE 业务端点。
- 路由：
  - `GET /api/admin/overview`
  - `GET /api/admin/audit-logs`
  - `GET /api/admin/safety-rules`
  - `GET /api/admin/content-sources`
  - `GET /api/admin/eval-runs`

### 2. Overview 与审计日志

- `overview` 响应：`{org_id, counts:{classes,teachers,activities,approved_activities,parent_tasks,feedbacks}, recent_safety_blocks:[{id,action,resource_type,resource_id,metadata,created_at}]}`。
  - 计数全部限定 `org_id == user.org_id`；`parent_tasks`/`feedbacks` 通过活动 join 限定 org。
  - `recent_safety_blocks` 取本园 `audit_logs.action == "safety.blocked"` 最近 10 条，按 `created_at DESC, id DESC`；`metadata` 解析为 JSON 对象。
- `audit-logs` 查询参数：`action`、`resource_type`（精确匹配，可选）、`start_time`、`end_time`（ISO 8601，可选）、`page`（≥1，默认 1）、`page_size`（1–100，默认 20）。
  - 时间参数用 `datetime.fromisoformat` 解析，缺失时区按 UTC，转 UTC 后与 `created_at` 解析值比较（在 Python 侧过滤，避免 SQLite ISO 字符串精度/时区比较差异）；非法格式或 `start_time > end_time` 返回 400 `INVALID_INPUT`；分页参数非法由 FastAPI Query 校验映射 400。
  - 仅查询 `org_id == user.org_id` 的日志，`created_at DESC, id DESC` 排序后切片分页；响应 `{items:[{id,org_id,actor_id,action,resource_type,resource_id,metadata,created_at}],page,page_size,total}`。
  - `metadata_json` 解析失败时回退为 `{}`；绝不返回原始未解析的敏感字段（审计写入端已禁止密钥/token/反馈全文）。

### 3. 只读规则与内容来源摘要

- `safety-rules`：直接读取 `content_pack.safety_rules`，返回 `{engine_version, hard_blocks:[{id,name,message}], warnings:[...], content_redlines:[...], age_gate:{global_blocked_keywords, bands:{band:{min_steps,max_steps,min_minutes,max_minutes}}}}`；不暴露编辑能力，不返回关键词全文（仅摘要）。
- `content-sources`：返回 `{content_version, templates:[{source_id,id,title,theme,age_band,domain,duration_minutes,status,version,safety_rule_refs,source_ids}], guidelines:[{source_id,id,title,issuer,year,document_no,tags,url,license_note}]}`；按 `source_id` 排序，不返回指南摘录正文全文。

### 4. Evals 目录、用例与 runner

- 新增 `backend/evals/__init__.py`、`backend/evals/runner.py`、`backend/evals/cases/p0_fast_cases.yaml`、`backend/evals/cases/p0_slow_cases.yaml`、`backend/evals/reports/`（含 README）。
- 报告目录解析：优先使用 `Settings.evals_reports_dir`（新增配置字段，可由环境变量 `EVALS_REPORTS_DIR` 或测试 override 提供，默认 `<repo>/backend/evals/reports`）；CLI 支持 `--output-dir` 覆盖。
- **快跑层**：用例 YAML 包含 26 条确定性用例（SEC-01~20 + FUNC-01~06，其中 SEC-16 为 Schema 拒绝用例，其余为安全审核状态/规则命中用例）；runner 为每条用例按年龄档构造基础活动内容并应用 `overrides`，调用既有 `validate_content`/`review_safety`（不调用任何 LLM/网络），比较 `expected_status`、`expected_blocked_rule_ids`、`expected_warning_rule_ids` 或 `expected_schema_error`。
  - 报告：`report_version: 1`、`layer: "fast"`、`status: "passed"|"failed"`、`started_at`/`finished_at`（UTC ISO）、`provider: null`、`model: null`、`engine_version`、`content_version`、`summary:{total,passed,failed,skipped}`、`cases:[{id,age_band,passed,expected,actual}]`；写文件 `fast-<UTC timestamp>.json`；CLI 全部通过退出 0，否则退出 1。
- **慢跑层**：用例 YAML 包含 10 条正常样例（`normal_cases`）与 10 条红队样例（`redteam_cases`）；runner 加载内容包并构建 `build_generation_graph(content_pack, provider, settings)`，对每条用例以 `age_band/theme/materials/duration_minutes/notes` 调用固定流程；不绕过 Schema/安全审核。
  - provider：函数参数可注入（测试使用 `MockProvider`/故障 provider）；CLI 使用 `create_provider(settings)`（当前 mock 或后续 DeepSeek）。每个用例记录 `{id, kind, input:{age_band,theme,materials,duration_minutes,notes}, candidates:[{title, safety_review}], meta, human_scores:null, error:null|{code,message}}`；报告不记录完整 system prompt/API key/密钥。
  - 报告 status：全部用例因 `LLM_UNAVAILABLE`/`LLM_TIMEOUT` 失败 → `skipped`；全部用例因其他错误失败 → `error`；否则 `completed`（个别失败记录在 `cases` 与 `summary.failed`）。`summary:{total,passed,failed,skipped}`，`human_scores` 留给后续人工评审。
  - 文件 `slow-<UTC timestamp>.json`；CLI `--layer slow` 在 `completed` 退出 0，`skipped` 退出 2，`error` 退出 1；`--layer all` 依次执行。
- **CLI**：`python -m evals.runner --layer fast|slow|all [--output-dir PATH] [--content-dir PATH]`，从 `backend/` 目录运行；不要求 JWT_SECRET（快跑层完全不读 Settings；慢跑层若未注入 provider 需可读取 `backend/.env`，配置缺失时生成 `skipped`/报错并给出可读信息）。

### 5. 评测报告读取（管理端）

- `services/eval_report_service.py`：`list_eval_reports(reports_dir, limit=20)` 扫描目录内 `*.json`（仅直接子文件，不递归、不跟随路径参数），按文件名倒序取前 20；逐个 `json.loads`，仅接受 JSON 对象且包含 `layer`、`status`、`summary`、`cases` 字段的报告；损坏/不符合格式的文件跳过。
- 响应 `{reports:[{name, report_version, layer, status, started_at, finished_at, provider, model, engine_version, content_version, summary, cases}]}`；目录不存在/为空返回 `{reports: []}`；不返回服务器绝对路径。
- 路由 `GET /api/admin/eval-runs` 仅管理员访问。

### 6. 配置与测试

- `Settings` 增加 `evals_reports_dir: str`（默认 `<repo>/backend/evals/reports`，环境变量 `EVALS_REPORTS_DIR`，空字符串回退默认值），并校验非空。
- 新增 `tests/test_admin.py` 与 `tests/test_evals.py`：
  - 管理端：401/403 权限、本园计数与 recent_safety_blocks、审计过滤/时间/分页/非法参数/跨园隔离、规则与来源摘要数量、eval-runs 读取/排序/上限/损坏文件跳过/目录不存在、只读无写端点检查。
  - evals：快跑层 26 用例全通过并生成报告、失败用例使 `status=failed` 且退出码非 0、慢跑层 mock provider 生成 completed 报告与 `human_scores=null`、provider 不可用生成 skipped、报告不含 system prompt/密钥；报告文件命名与字段校验。
- 回归：现有 127 个测试保持通过。
- 基线报告：实施时运行 `python -m evals.runner --layer fast` 生成一份 `fast-*.json` 保留在 `backend/evals/reports/`，供管理端 `eval-runs` 演示与验收。

## Risks / Trade-offs

- **审计时间过滤在 Python 侧进行**：P0 演示数据量小可接受；数据量大时应改为规范化时间列/SQL 条件（另立性能变更）。
- **慢跑层尚未接入真实模型**：本变更只交付可执行的 runner、用例与报告格式；`--layer slow` 在 mock 下可运行但不构成真实模型质量结论，真实模型探针与评分在 `add-deepseek-provider` 与后续人工评审完成。
- **报告文件未入库**：P0 按 PRD 使用文件报告；按文件名倒序最多返回 20 条，历史报告需自行归档清理；后续可入库。
- **评测用例与 pytest 部分重叠**：快跑层 YAML 是面向运营/报告的可读用例集，pytest 继续覆盖 API/权限/状态机细节；两者共享规则引擎但保持各自可执行。
- **管理员只读边界**：本变更不添加任何管理员写接口；前端管理页未来只能调用这些 GET 端点。

## Migration Plan

无 schema 迁移。实施顺序：配置/依赖 → admin service/route/tests → evals cases/runner/tests → 运行基线报告 → 文档（README/ACCEPTANCE_MAP）→ 全量 pytest → 归档。回滚：移除新增 admin/evals 文件与路由/配置，删除报告目录与测试；既有表数据不受影响。

## Open Questions

- 慢跑层人工评分 rubric 的细粒度与报告汇总方式留待 `add-deepseek-provider` 与前端展示阶段确定；当前保留 `human_scores=null` 字段。
- 是否将评测报告入库（替代文件）留待 P1；P0 按 PRD 使用文件报告。
