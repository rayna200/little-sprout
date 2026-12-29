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

## 12. Gap 阻塞项决策（2026-12-29）

按 PRD §14 逻辑一致性约束（审核绑定版本、生成不落库、不信任客户端、服务端重审、状态不漂移）作如下决定，并据此实现：

### C-02 审核结果落库范围

- `safety_reviews` 只保存**已持久化的 `activity_versions`** 的审核记录；P0 每个版本创建时生成且仅一条 `safety_review`，绑定该版本。
- 生成/保存/PATCH 被阻断且未创建版本时，不写 `safety_reviews` 或业务表；改为在 `audit_logs` 写入安全事件 `safety.blocked`（metadata 仅含 route、rule_ids、engine_version 等摘要，不含 prompt/token/key/儿童信息），满足后续管理端“最近安全阻断”的可观测需求。
- 已保存版本均已通过或带 warning 通过审核（`passed`）；待教师确认 warning。

### C-03 确认时审核语义

- `approve` 不重新运行规则引擎；按 §14.4 校验当前最新版本绑定的最新（P0 唯一）`safety_review` 为 `passed`，并处理 warnings 的显式确认（`warnings_acknowledged=true`）。
- 只有 PATCH 生成新版本时才重新执行 Schema/来源/安全审核并生成新 `safety_review`（`warnings_acknowledged=false`）。`approved` 不可变；需要修改必须新建活动/新版本（P0 新建）。
- PRD M3“提交教师确认前重新执行”解释为：确认必须校验最新版本已执行并绑定的审核结果，不得使用旧版本或客户端伪造审核。若未来要做规则热更新重审，另立变更。

### A-01 PATCH 可编辑字段与语义

- PATCH 仅允许本人班级的 `draft` 活动；请求体严格 schema（额外字段拒绝）。
- 允许字段：`title`、`domain`、`duration_minutes`、`materials`、`steps`、`safety_notes`、`observation_indicators`、`home_extension`。
- `requires_adult` 只能为 `true`（传 `false` 校验失败）；`sources` 不允许客户端提交（由服务端按检索结果重建）；`theme`、`class_id`、`age_band`、`status`、`current_version_id`、`org_id`、`teacher_id` 等不可修改（出现即 400 `INVALID_INPUT`）。
- 合并更新后服务端重新执行主题-年龄矩阵校验、按 `class.age_band + activity.theme + 合并后 materials` 重新检索、Schema 校验、来源校验与安全审核；通过则创建 `version_no+1` 与新 `safety_review`（`warnings_acknowledged=false`）；阻断返回 422 `SAFETY_BLOCKED` 且不产生新版本。

### M-02 API 请求/响应契约（摘要）

- 统一前缀 `/api`；认证 `Authorization: Bearer <JWT>`；所有响应带 `X-Request-Id` 响应头；错误体 `{ "error": { "code", "message", "details"? }, "request_id" }`。
- 错误码→HTTP 状态：`AUTH_REQUIRED` 401；`FORBIDDEN` 403；`CLASS_NOT_FOUND`/`ACTIVITY_NOT_FOUND`/`TASK_NOT_FOUND` 404；`INVALID_INPUT`/`THEME_AGE_NOT_SUPPORTED` 400；`SCHEMA_VALIDATION_FAILED`/`SAFETY_BLOCKED` 422；`ACTIVITY_IMMUTABLE`/`ACTIVITY_NOT_APPROVED`/`WARNINGS_NOT_ACKNOWLEDGED` 409；`RATE_LIMITED` 429；`LLM_TIMEOUT` 504；`LLM_UNAVAILABLE` 503。
- `POST /api/auth/login`：`{username,password}` → `{access_token, token_type, user:{id,username,display_name,role,org_id}}`；失败统一 401 `AUTH_REQUIRED`（不区分账号是否存在）；连续第 6 次错误 429 `RATE_LIMITED`（5 次失败后锁定，窗口 15 分钟，成功登录清空计数）。
- `GET /api/auth/me` → user 对象；`GET /api/classes` → `{classes:[{id,org_id,name,age_band,teacher_id,created_at}]}`。
- `POST /api/activities/generate` body：`class_id`、`theme`、`materials` 必填；`materials` 1–8 项且每项 ≤40 字；`duration_minutes` 可选（5–30，作为目标时长，provider 在年龄段允许区间内取最接近值）；`notes` 可选 ≤500 字。响应：`{candidates:[...], meta:{provider,model,prompt_version,latency_ms,repair_count,mock}}`。
- `POST /api/activities` body：`{class_id, theme, candidate:{...完整活动内容字段；safety_review 可选并忽略}}` → 201 活动详情。
- `PATCH /api/activities/:id` body：仅 A-01 允许字段的部分更新 → 200 活动详情。
- `GET /api/activities?class_id&status&theme&page=1&page_size=20` → `{items:[summary],page,page_size,total}`；`page_size` 1–100。
- `GET /api/activities/:id` → 活动详情：`id,org_id,class_id,teacher_id,title,age_band,theme,status,current_version_id,created_at,updated_at,approved_by,approved_at,archived_by,archived_at,current_version{id,activity_id,version_no,content,generation_meta,created_by,created_at},latest_safety_review{id,activity_version_id,status,warnings,blocked_rules,engine_version,warnings_acknowledged,created_by,created_at},parent_task_count`。
- `POST /api/activities/:id/approve` body `{warnings_acknowledged?: bool}` → 200 活动详情；`POST /api/activities/:id/archive` → 200 活动详情。
- `GET /api/health` → `{status,database,provider:{mode,configured},content:{version,templates,guidelines},safety_rules:{engine_version}}`；DB 不可读时返回 503 且 `status=unhealthy`。
- 状态迁移：`draft --approve--> approved --archive--> archived`；`draft --archive--> archived`；对 `approved` 做 PATCH/approve 或对 `archived` 做 PATCH/approve/archive 返回 409 `ACTIVITY_IMMUTABLE`（状态冲突统一语义）。

### M-04 审批人/归档字段

- 保持 P0 9 张表不变；在 `activities` 增加审计列：`approved_by TEXT NULL`、`approved_at TEXT NULL`、`archived_by TEXT NULL`、`archived_at TEXT NULL`（逻辑引用 `users.id`）。
- `approve` 写入 `approved_by`/`approved_at`；`archive` 写入 `archived_by`/`archived_at`；同时写 `audit_logs`。`GET /activities/:id` 返回这些字段。

### C-04 登录标识

- P0 只支持 `username` + 密码登录（与 `users.username UNIQUE`、§6.1 `{username,password}` 一致）；不实现邮箱字段或邮箱登录。PRD §M1“邮箱/用户名”按 `username` 解释（后续文档修订另议）。

### 其他实现约定（与 gap 清单对应）

- **内容来源 ID**：模板 `id` 为 snake_case（如 `sink_float_34`），其来源 ID 为 `template:<id>`；指南 frontmatter `id` 为 `guide` 短名（如 `3-6-science-inquiry`），其来源 ID 为 `guide:<id>`。模板 `source_ids` 必须包含自身 `template:<id>` 并可解析到现有指南。
- **安全规则 ID**：Hard Block 用 `SR-01`~`SR-12`，Warning 用 `SR-W01`~`SR-W06`；年龄门用 `AGE-01`（步骤数）、`AGE-02`（时长）、`AGE-03`（年龄段认知/记录要求）、`AGE-04`（任意年龄精确称量/复杂变量/抽象符号）；内容红线用 `CR-01`~`CR-06`（诊断/排名/小学化/广告/夸大/依赖）。
- **规则文本匹配**：关键词命中使用“同一字段、关键词前 8 字符内若出现否定词（不/勿/禁止/避免/远离/严禁/不得/无/没有）则不视为命中”，避免把安全提示中的“不用玻璃杯/不品尝/不用激光”等误判为危险内容。
- **数据表**：9 张表按 PRD §5.2 字段 + `activities` 上述 4 个审计列；SQLite 开启外键约束与 WAL。

## 13. 实施决策记录（2026-12-29）

- **Python 3.13.17 依赖探针通过**：FastAPI 0.170.2、Pydantic 2.14.4、SQLAlchemy 2.1.10、LangGraph 1.3.6、PyJWT 2.15.1、bcrypt 5.1.0、PyYAML 6.0.5、pytest 9.2.0、httpx 0.29.0；全量锁定版本见 `backend/requirements.txt`（pip freeze，55 行）。无需回退 Python 3.11。
- 运行时实现：SQLite WAL + 外键 PRAGMA；9 张表 + `activities` 4 个审计列；mock provider 离线运行，不访问网络。
- 真实 DeepSeek provider 在本变更中为占位实现：`LLM_PROVIDER=deepseek` 且配置齐全可启动，但调用返回 `LLM_UNAVAILABLE`；真实调用与探针归后续 `add-deepseek-provider`。
- 实际 API/错误码/状态迁移按第 12 节实现；`GET /api/health` 在数据库不可读时返回 503 + `status=unhealthy`。
- 测试结果：`backend` 快跑套件 **102 passed**；验收 ID → 测试映射及未覆盖项见 `backend/tests/ACCEPTANCE_MAP.md`。
- 本变更不实现管理端只读 API/页面、家长任务/反馈/班级汇总、真实 DeepSeek 调用、前端与 Docker；这些验收项归属后续变更。

