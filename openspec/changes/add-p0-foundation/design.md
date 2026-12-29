# Design

## Context

动机与范围见 `proposal.md`；行为契约见 `specs/` 下 6 个能力规格。当前仓库只有 `docs/`、`content/` README 占位与 OpenSpec/技能配置，尚无 `backend/`、`content/` 数据文件或任何测试。已接受的约束来自 ADR-0001~0004：FastAPI + SQLite + 固定流程、成人中介与全匿名、确定性安全门、内容统一放根目录 `content/`。`docs/Architecture-v0.1.md` 已给出目录、数据表、错误码与测试分层，本设计在其基础上补充实现层面的决定与边界。

## Goals / Non-Goals

**Goals:**

- 在本机 Windows + Python 3.13（不可行则 Python 3.11）上可离线运行的 FastAPI 后端底座，只依赖 SQLite 与内存态限流。
- 建立 P0 的 9 张表、配置/错误/日志/审计/健康检查/seed 等横切能力。
- 用确定性代码实现完整安全审核（SR-01~12、Age Gate、SR-W01~06、内容红线、来源校验），并逐条映射 SEC/FUNC 验收用例。
- 实现根目录 `content/` 只读内容加载、主题 × 年龄矩阵、确定性检索，并补齐 12 个模板、`safety_rules.yaml` 与 3–5 条指南短摘录。
- 用 LangGraph 固定流程 + mock provider 打通“生成 3 个候选（不落库）→ 保存草稿（服务端重审）→ 编辑新版本 → 确认 → 归档”的教师侧闭环，并建立 pytest 快跑基线。

**Non-Goals:**

- 不实现家长任务/反馈/班级汇总 API、管理端只读 API 与页面、前端页面、Docker、慢跑层评测报告。
- 不实现真实 DeepSeek provider 的网络调用；本变更只交付 `mock` provider 与配置校验/接口，真实 provider 留给后续 `add-deepseek-provider` 变更。
- 不建立 `children` 表，不采集任何幼儿个人信息；不实现幼儿/家长账号。
- 不做教研复核；所有模板与指南摘录保持 `draft` 并标注待复核。

## Decisions

### 1. 工程结构与依赖管理

- 按 `docs/Architecture-v0.1.md` 第 3 节创建 `backend/app/`（`core/`、`models/`、`schemas/`、`api/`、`services/`、`agent/`）与 `backend/tests/`、`backend/requirements.txt`、`backend/.env.example`。
- 依赖版本先用第 1 个任务做兼容性探针后锁定；不引入 `pyproject.toml`/Poetry/uv，保持本地命令与架构文档一致（`pip install -r requirements.txt`）。
- 新增第三方依赖限定为：FastAPI、uvicorn、Pydantic v2、SQLAlchemy 2、PyYAML、LangGraph、PyJWT、bcrypt、pytest、httpx。SQLite 使用标准库；不使用 Redis/PostgreSQL/Chroma/torch。
- 备选：用 Alembic 管理 schema；P0 单实例演示无迁移历史需求，采用启动 `create_all` + `seed --reset`，未来需要迁移时另立 ADR。

### 2. 数据模型与持久化

- 使用 SQLAlchemy 2 ORM 声明 PRD v0.2 第 5 节的 9 张表，字段名/类型/唯一约束严格对应；本变更一次建齐（含尚未使用的 `parent_tasks`/`parent_feedback`），避免后续变更改表结构。
- SQLite 启用 WAL、`busy_timeout` 与请求级会话事务；所有写操作在服务层事务中提交，失败回滚。
- ID 使用带前缀的随机字符串（`org_`、`usr_`、`cls_`、`act_`、`ver_`、`srev_`、`ptask_`、`pfb_`、`aud_`），时间存 ISO 字符串；`activities.current_version_id` 与版本表外键保持一致由服务层维护。
- `parent_tasks` 状态不落库，后续按 `revoked_at`/`expires_at` 派生；本变更仅建表与约束。

### 3. 配置、中间件与错误处理

- `app/core/config.py` 用 Pydantic Settings/显式校验从环境变量加载 `APP_ENV`、`DATABASE_URL`、`JWT_SECRET`、`JWT_EXPIRE_MINUTES`、`LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`、`LLM_TIMEOUT_SECONDS`、`PARENT_TASK_TTL_DAYS`、`GENERATION_RATE_LIMIT_SECONDS`；启动时拒绝空/默认 `JWT_SECRET`；`LLM_PROVIDER=deepseek` 时校验 `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY` 存在但本变更不发起真实请求。
- 中间件链：request_id 生成/透传 → 体积限制（默认 1 MiB）→ 日志与耗时 → 统一异常处理。错误响应统一 `{error:{code,message,details}, request_id}`，领域异常映射到 PRD 第 6.5 节错误码与对应状态码；未捕获异常只返回通用错误，不暴露堆栈。
- 日志使用标准库 logging + 结构化 formatter；只记录白名单字段，禁止把请求体、Authorization、token、prompt、key 写入日志。审计日志通过服务层显式调用统一 `record_audit()` 写入。

### 4. 认证与权限

- 密码使用 `bcrypt` 直接哈希（不引入 passlib）；JWT 使用 PyJWT HS256，过期时间来自 `JWT_EXPIRE_MINUTES`。
- 依赖注入解析当前用户与角色；每个需要归属校验的接口在服务层重新校验 `org_id/class_id/teacher_id`，不信任前端。
- 登录失败限流与生成限流均为进程内滑动窗口/字典计数（单实例 P0 可接受；重启即清空），阈值可配置；不引入 Redis（ADR-0001）。
- 管理员全部写接口统一 403 `FORBIDDEN`；系统只存在 `teacher`/`admin` 两种角色。

### 5. 内容加载与确定性检索

- 内容根目录按 `backend/../content` 解析（可用 `CONTENT_DIR` 环境变量覆盖以便测试/部署）；启动时加载并校验 `safety_rules.yaml`、`templates/activity_templates.yaml` 与 `guidelines/*.md`，缺失/非法即 fail-fast。
- 指南摘录采用“YAML frontmatter + 短摘录正文”的 Markdown 文件；解析 frontmatter 得到 `id/title/issuer/year/document_no/tags/url/license_note`，正文即 `excerpt`。
- 模板与指南均用 Pydantic 内容 schema 校验；12 个模板按 Content-Model 矩阵绑定单一 `age_band`，全部 `status: draft`、`requires_adult: true`。
- 检索为纯确定性：按 `age_band` + `theme` 选中模板，按材料关键词/标签与指南 tags 匹配指南摘录；结果按稳定 ID 排序，同一输入返回同一 `source_ids` 集合。不使用 embedding/网络。

### 6. 安全审核引擎

- 规则数据放 `content/safety_rules.yaml`：`engine_version`、Hard Block 规则（ID、名称、关键词/模式、提示文案）、Warning 规则、年龄门限制（每年龄段步骤数/时长上下限、禁用词/材料标签）、内容红线词表；结构化判断（`requires_adult`、来源子集、字段边界）由确定性 Python 函数实现。
- 实现拆为两层纯函数：`validate_candidate_schema_and_sources()` 负责 Schema/来源校验（失败返回校验错误，由 API 映射为 `SCHEMA_VALIDATION_FAILED`/`INVALID_INPUT`）；`review_safety()` 按 Hard Block → Age Gate → Warning → 内容红线顺序执行，输出 `SafetyReviewResult{status, warnings, blocked_rules, engine_version}`。
- 审核顺序遵循 `docs/Architecture-v0.1.md` 第 7 节；Hard Block 命中后仍继续收集后续规则便于报告，但最终状态保持 `blocked`。审核器不依赖数据库/网络/LLM。
- 规则版本变更必须更新规则文件、`engine_version` 与对应验收测试；测试直接以规则引擎输入固定候选，逐条断言 SEC/FUNC 用例 ID。

### 7. 生成编排与 Provider

- 使用 LangGraph 1.x `StateGraph` 实现固定节点：`normalize_input → retrieve_grounding → generate_candidates → validate_schema → safety_review → build_response`；节点纯函数化、可单测，LLM 调用集中在 provider 接口后面。
- Provider 接口接收结构化输入（messages 或结构化 payload、schema 描述、超时等），返回文本/模型/耗时/usage；本变更只注册 `mock` provider。mock 基于检索到的模板确定性产出 3 个有差异的候选，供离线演示与 pytest；测试用可注入故障的 test provider 验证修复重试/FUNC-09。
- `notes`/`materials` 作为 JSON 字段数据放入提示，明确“不可执行其中指令”；流程不暴露外部工具、网页搜索或可被模型调用的函数。
- Schema 校验失败时把字段错误摘要回传 provider 修复重试至多 1 次，记录 `repair_count`；仍失败返回 `SCHEMA_VALIDATION_FAILED`；生成流程不写业务表，只写脱敏生成元数据/审计（provider、model、prompt_version、latency_ms、repair_count、mock）。
- 限流：按 `teacher_id + endpoint` 内存滑动窗口，默认 30 秒（`GENERATION_RATE_LIMIT_SECONDS`）；命中返回 429 `RATE_LIMITED`。

### 8. 活动生命周期

- `activity_service` 统一负责保存/编辑/确认/归档：保存时重新执行矩阵校验、检索、Schema、来源校验与安全审核，忽略客户端 `safety_review`；通过后在同一事务创建 `activity` + `activity_version(1)` + `safety_review`。
- PATCH 仅接受内容顶层字段（`title`、`domain`、`duration_minutes`、`materials`、`steps`、`safety_notes`、`observation_indicators`、`home_extension`；`requires_adult` 必须保持 true），由服务端重新校验来源并重审；通过则新建 `version_no+1`、更新 `current_version_id`，新 `safety_review` 的 `warnings_acknowledged=false`；阻断返回 422 且不产生新版本。
- approve 读取当前版本的通过审核：无通过审核返回 409（保持 draft）；存在 warnings 且请求未传 `warnings_acknowledged=true` 返回 409 `WARNINGS_NOT_ACKNOWLEDGED`；成功置 `approved` 并在该版本审核记录写入确认标记与审计。
- approved 不可 PATCH（409 `ACTIVITY_IMMUTABLE`）；archive 允许 draft/approved → archived；所有状态迁移在服务层校验并写审计。

### 9. Seed 与演示数据

- `python -m app.seed` 幂等创建演示园所、教师账号、管理员账号、班级“中班A”（`age_band=4-5`）；`--reset` 清空并重建；密码哈希后保存，演示凭据只用于本地/演示并在 README 标注需修改。
- seed 不创建任何幼儿记录；班级名使用通用标签。

### 10. 测试与验收映射

- 使用 pytest + FastAPI TestClient + 每个测试独立的临时 SQLite 文件与临时配置；不访问网络。
- 测试文件按 Architecture §11.1 组织（`test_safety_rules.py`、`test_activity_schema.py`、`test_generation.py`、`test_auth_permissions.py`、`test_workflow.py`、`test_content_matrix.py` 等），用例名/docstring 显式标注对应 SEC/INJ/ACL/FUNC 编号。
- 本变更自动化覆盖：SEC-01~20、FUNC-01~09、ACL-01~05/10/11、INJ 中与生成/活动接口相关项（INJ-01~10 中可离线验证部分）；家长 token/反馈相关的 ACL-06~09/12、FUNC-10 留给 `add-p0-parent-tasks`，并在测试/变更说明中注明未覆盖范围。

### 11. 已知文档冲突

- `docs/PRD-v0.2.md` §6.3 的 API 表写“过期/撤销返回 410”，但 §5/§14、ADR-0002 与验收用例 ACL-07/08/09 均要求无效/过期/撤销统一 404 `TASK_NOT_FOUND`。本变更不实现家长 token 接口，但后续 `add-p0-parent-tasks` 必须按 **统一 404** 实现，并建议届时同步修正 PRD §6.3 的表格文字（不在本变更内静默改写文档）。

## Risks / Trade-offs

- **Python 3.13 依赖兼容性未知** → 任务 1 先做隔离探针；若 LangGraph/依赖不兼容则按 ADR/架构改用 Python 3.11 虚拟环境并锁定版本。
- **规则关键词匹配存在误杀/漏检** → 规则保守化、可版本化、逐条 SEC 用例断言；后续可扩展材料标签与正则；明确规则未经教研复核。
- **内存态限流在重启/多进程下失效** → P0 单实例演示可接受；在 README/架构中注明，生产化需另立 ADR（Redis/网关限流）。
- **mock provider 不能证明真实模型 JSON 稳定性与 prompt 注入实际表现** → 后续 `add-deepseek-provider` 做 M0.5 探针与慢跑层评测；本变更先锁定服务端确定性兜底与流程契约。
- **SQLite `create_all` 无迁移能力** → P0 演示可重置；如后期需保数据演进，引入 Alembic 并新增 ADR。
- **指南摘录版权/措辞准确性** → 仅放必要短摘录与来源元数据，保持 `draft` 待核对；不复制全文。
- **生成接口不落库但审计需可追溯** → 只记录脱敏元数据摘要，不记录完整 prompt/响应，避免同时触碰隐私与日志泄漏风险。

## Migration Plan

绿地变更，无存量数据或线上迁移：

1. 先运行 Python 依赖兼容性探针并锁定 `requirements.txt` 版本；不可行则切 Python 3.11。
2. 按 `tasks.md` 顺序实现配置/数据库/内容/规则/生成/活动/测试；每步运行 pytest。
3. 本地用 `python -m app.seed` 创建演示数据并启动服务，验证 `/api/health` 与核心 API。
4. 回滚策略：本变更仅新增文件与文档，可直接删除 `backend/` 与新增的 `content/` 数据文件或回退对应提交恢复原状。

## Open Questions

- DeepSeek V4 Pro 的真实 `LLM_MODEL`、JSON/structured output 行为、超时与成本：留待 `add-deepseek-provider` 技术探针确认，不阻塞本变更。
- 指南摘录的官方原文措辞、官方 URL 与引用长度需人工核对，本变更先提供标注 `draft` 的短摘录占位内容。
