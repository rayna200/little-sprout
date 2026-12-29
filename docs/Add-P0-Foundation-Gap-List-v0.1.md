# Add-P0-Foundation — PRD 对照 Gap 清单 v0.1

> 日期：2026-12-29  
> 状态：审计清单（**未修改** `docs/PRD-v0.2.md` 或 OpenSpec 正文）  
> 对照基准：`openspec/changes/add-p0-foundation/`（6 个 delta spec 的 42 条 Requirement + 25 个 tasks）  
> 对照主文档：[PRD v0.2](PRD-v0.2.md)  
> 辅助依据：[Safety-Rules v0.1](Safety-Rules-v0.1.md)、[Content-Model v0.1](Content-Model-v0.1.md)、[Architecture v0.1](Architecture-v0.1.md)、[P0-Acceptance-Cases v0.1](P0-Acceptance-Cases-v0.1.md)、[Ethics-Threat-Model v0.1](Ethics-Threat-Model-v0.1.md)、ADR-0001~0004

## 0. 结论摘要

- 42 条 Requirement 中，PRD 有明确对应需求且能直接对应到清晰验收标准的较少；多数需求在 PRD 中只有原则性描述，具体细节/验收分布在 `P0-Acceptance-Cases-v0.1.md`、`Safety-Rules-v0.1.md`、`Content-Model-v0.1.md`、`Architecture-v0.1.md` 与 `Ethics-Threat-Model-v0.1.md`。
- 共识别 **34 条 gap**：**冲突 7 条**（高 3 / 中 3 / 低 1）、**缺失 20 条**（高 3 / 中 14 / 低 3）、**模糊 7 条**（高 1 / 中 2 / 低 4）。
- **2026-12-29 状态更新**：6 条阻塞项（C-02、C-03、A-01、M-02、M-04、C-04）已按 PRD §14 原则完成决策，写入 `openspec/changes/add-p0-foundation/design.md` 第 12 节；不再阻塞实现。
- 需要在开始实现前优先收敛的 Top 项：
  1. **C-02** 审核结果落库范围冲突（`M3 所有审核结果写 safety_reviews` vs 生成不落库/阻断不落库）。
  2. **C-03** 确认前是否重新运行安全审核冲突（`M3` vs `M4`/Spec）。
  3. **A-01** PATCH 草稿可编辑字段与 `theme`/`sources`/`requires_adult` 语义模糊。
  4. **M-02** `/activities/generate`、`POST/PATCH /activities` 等 API 请求/响应契约与输入限制缺失。
  5. **M-04** “记录审核人和时间”缺少 `approved_by/approved_at` 等落库契约。
  6. **M-05** PRD 缺少逐条验收标准映射（关键 ID 在独立验收文档）。
  7. **C-04** “邮箱/用户名登录”与 `users.username` 数据模型不一致。
- 说明：PRD 多处通过引用其他规范文档覆盖细节（如 M3 引用 Safety-Rules）；本清单把“PRD 自身未写清、必须查阅外部文档才能验收”的情况也列为缺口，并标注引用来源。

## 1. Gap 清单（按类型）

### 1.1 冲突（C）

| ID | 严重度 | PRD 位置及对照依据 | 冲突描述 | 建议处理（供后续文档修订，不直接改 PRD 正文） |
|---|---|---|---|---|
| C-01 | 高（属后续 `add-p0-parent-tasks` 范围） | PRD §6.3 `GET /parent/tasks/:token` 写“过期/撤销返回 410” vs §M5、§14.7、ADR-0002、ACL-07/08/09 要求无效/过期/撤销统一 `404 TASK_NOT_FOUND` | 同一状态两套状态码；§6.3 也未覆盖“无效 token”是否 404 | 统一采用 **404 `TASK_NOT_FOUND`**（与 §M5/§14.7/验收一致），在 `add-p0-parent-tasks` 变更时同步修正 §6.3 表格 |
| C-02 | 高 | ✅ 已决策（design.md §12）PRD §M3“所有审核结果写 `safety_reviews` 和审计日志” vs §M2/§14.3“生成不落库”、§M4“仅 passed 才创建 activity+version+safety_review”、spec `safety-review`/`activity-lifecycle`（被阻断候选不写 activity/version/safety_review） | 被阻断的生成/保存候选没有 `activity_version_id`，无法满足 `safety_reviews` 的外键/写入要求；而 §M7 管理端又需要“最近安全阻断/命中记录” | 明确 `safety_reviews` 仅保存**已创建版本**的审核；生成/被阻断事件写入 `audit_logs`（定义 action/metadata 结构）或新增事件表；修订 §M3 措辞并补验收 |
| C-03 | 高 | ✅ 已决策（design.md §12）PRD §M3“保存活动草稿前、提交教师确认前都要重新执行” vs §M4“最新版本安全审核必须 passed；有 warnings 时显式确认”、§14.4、spec `activity-lifecycle`（审批只校验最新版本已有审核，不重跑引擎） | 若 approve 时重跑引擎，可能产生新的审核记录/规则版本变化时的行为；若不重跑，则不符合 §M3 字面要求 | 二选一明确：① approve 时重新执行安全引擎并生成/更新绑定版本的审核；或② 审核绑定版本，approve 只校验该版本已有 `passed` 审核；同步修订 §M3/§M4 并补验收 |
| C-04 | 中 | ✅ 已决策（design.md §12）PRD §M1“邮箱/用户名 + 密码登录” vs §5.2 `users` 只有 `username`（无 `email` 字段）、§6.1 登录体 `{username,password}`、spec `identity-access` 仅 `username` | 登录标识与数据模型不一致，无法判断 P0 是否支持邮箱登录 | 确定 P0 登录标识：若仅用户名，删除“邮箱”表述；若支持邮箱，则增加字段、唯一约束、登录规则与验收 |
| C-05 | 中 | PRD §2.1 用户角色表列出“家长（手机 H5）”“幼儿（不直接使用产品）” vs §M1 角色仅 `teacher`/`admin`、§14.7 家长无账号、ADR-0002 幼儿无账号、spec `identity-access` 仅两种账号角色 | “用户角色”把家长/幼儿与账号角色混在一起，容易被实现为登录角色 | 明确账号角色仅 `teacher`/`admin`；家长是匿名 token 凭证（非账号角色）、幼儿无任何账号/接口；统一术语 |
| C-06 | 中 | PRD §M7“管理员只读为主/不允许管理员直接修改安全规则”、ACL-10“管理员调用写接口 403 或 404” vs spec `identity-access`/`activity-lifecycle` 要求管理员写接口统一 `403 FORBIDDEN` | 管理员调用写接口的响应不一致（403 vs 404），且“只读为主”含混（是否有例外写操作未定义） | 明确 P0 管理员对活动/账号/规则/内容写操作统一 403 `FORBIDDEN`（或统一 404），写入 PRD 与验收并同步 ACL-10 |
| C-07 | 低 | PRD §M2 候选 JSON 示例的 `safety_review` 只有 `status/warnings/blocked_rules`，§M3 审核输出含 `engine_version`；spec `activity-generation` 要求候选 `safety_review` 含 `engine_version` | 同一对象字段集合不一致，接口契约无法唯一确定 | 补全 §M2 示例并在 §6.2 明确候选 `safety_review` schema 含 `engine_version` |

### 1.2 缺失（M）

| ID | 严重度 | 缺失条目 | 证据与影响 | 建议处理 |
|---|---|---|---|---|
| M-01 | 中 | 启动配置 fail-fast 与环境变量契约 | PRD §10/§7.3/§13 仅说密钥走环境变量/不写日志；未要求空/默认 `JWT_SECRET` 拒绝启动、`LLM_PROVIDER=deepseek` 缺配置拒绝启动；`APP_ENV/DATABASE_URL/JWT_EXPIRE_MINUTES` 等 env 清单只在 Architecture §12.1；spec `platform-core` 要求 fail-fast | 在 PRD §8/§10 增补环境契约与启动校验要求，并补验收（默认密钥启动失败、mock 离线启动成功） |
| M-02 | 高 | ✅ 已决策（design.md §12）API 请求/响应契约和输入限制 | PRD §6 只有端点表：缺 `/activities/generate` 请求字段必填/可选与长度/数量限制（`notes`/`materials`/`theme`/`duration_minutes`）、`POST /activities` 与 `PATCH /activities/:id` 请求体、候选 wrapper 结构、`/auth/login` user 对象、`/auth/me`、`/classes`、活动列表/详情响应字段、分页参数/默认值/排序、`GET /activities/:id` 的“任务数”定义（总数/active/未过期？）、health 响应 schema | 在 PRD §6 或独立 OpenAPI 契约中补齐 schemas、示例、字段约束与验收 |
| M-03 | 中 | 错误码到 HTTP status 的完整映射、成功响应 `request_id`、未捕获异常行为 | PRD §6.5 列错误码但只在个别位置给出状态码（`SAFETY_BLOCKED` 422、`THEME_AGE_NOT_SUPPORTED` 400）；`LLM_TIMEOUT`/`LLM_UNAVAILABLE`/`SCHEMA_VALIDATION_FAILED`/`ACTIVITY_IMMUTABLE`/`ACTIVITY_NOT_APPROVED` 等未逐一映射；§6 只定义错误响应含 `request_id`，未说明成功响应/响应头是否携带 `request_id`；未明确未捕获异常不返回堆栈 | 增加“错误码→HTTP 状态码”总表、`request_id` 响应契约（成功与失败）、未知异常封装/no-stack 规则及对应验收 |
| M-04 | 高 | ✅ 已决策（design.md §12）审批人/审批时间及归档操作者/时间的落库契约 | PRD §M4 要求“状态变为 approved，记录审核人和时间”，但 §5.2 `activities`/`safety_reviews` 无 `approved_by`/`approved_at` 字段；`safety_reviews.created_by` 语义是 `system/usr_...`（审核创建者），`created_at` 是审核时间；归档操作者/时间也无表字段（仅 `audit_logs`）；spec `activity-lifecycle` 要求记录确认人/时间 | 明确落库位置：增加 `approved_by/approved_at`（及归档对应字段）到 `activities`，或明确以 `audit_logs` 为权威记录并定义查询契约；同步修订 §5.2/§M4 |
| M-05 | 高 | PRD 逐条验收标准映射不足 | PRD §9.1 仅“至少 30 个用例、全部通过”的通用目标，§9.3 是粗粒度 checklist；具体 SEC-01~20/INJ-01~10/ACL-01~12/FUNC-01~10 只在 `P0-Acceptance-Cases-v0.1.md`；PRD 未按 Requirement 关联验收 ID，且大量 foundation 需求在 PRD 内无验收：启动校验、health 降级、seed reset/幂等、日志脱敏细节、检索确定性、content fail-fast、管理员写 403、登录限流、只读不写审计、审批人记录等 | 在 PRD §9 将验收文档声明为规范性附件，增加“需求→验收用例 ID”映射表；补充缺失用例或标注由对应外部文档承接 |
| M-06 | 中 | `content/` 内容包契约 | PRD §5.2/§7.4 只说使用根目录 `content/` 的 Markdown/YAML 与稳定 `source_id`；未写 `content/safety_rules.yaml` 精确路径与 schema（只在 Architecture §7）、模板/指南完整字段（在 Content-Model）、12 个模板矩阵与 `status: draft`（在 Content-Model）、来源 ID 前缀 `template:`/`guide:`、内容缺失/非法时启动失败；需查多份文档才能确定规范 | 在 PRD 明确内容包文件清单、只读/失败策略与必填字段，并引用 Content-Model/Safety-Rules 的 schema 作为规范附件；补验收 |
| M-07 | 中 | `sources` 非空与来源校验边界 | PRD §5.3 仅写 `sources`“必须 ⊆ 本次检索来源 ID”，空数组在子集规则下真空成立；spec `content-grounding`/`safety-review` 要求非空且可解析；PRD 未说明候选是否必须至少引用模板 ID、指南 ID 如何映射、PATCH 后按哪次检索校验 | 明确 `sources` 最少 1 项、允许的来源类型/ID 规则、保存/编辑时服务端重新检索并校验；修订 §5.3/§14.3 |
| M-08 | 中 | 生成元数据的存储与传递 | PRD §M2/§M8 要求记录 provider/model/prompt_version/latency/repair_count/是否降级，但 `/activities/generate` 不落库；§5.2 `activity_versions.generation_meta_json` 只在保存后存在；未定义生成元数据暂存/传递方式、如何绑定用户选中的候选、如何防客户端篡改；PRD“是否降级”与“不自动换模型/无降级”关系不清（spec 用 mock flag） | 定义非落库生成元数据记录位置（结构化日志/审计/服务端会话）与保存时服务端重建/可信传递规则；明确字段（provider/model/prompt_version/latency/repair_count/mock）并修正“降级”措辞 |
| M-09 | 中 | 数据模型约束与基数细节 | PRD §5.1/§5.2 给关系但不明确：外键是否数据库强制、删除/更新级联策略、`activities.current_version_id` 与 `activity_versions.activity_id` 的循环引用创建顺序、`safety_reviews` 与版本是 1:1 还是 1:N 及“最新审核”排序/唯一性、`warnings_acknowledged` 归属哪条审核、`safety_reviews.created_by` 语义；spec 要求唯一约束与“最新版本审核”判定 | 明确 FK/级联/事务顺序、每版本审核唯一或最新定义、确认字段所属记录，并补 schema/验收测试 |
| M-10 | 中 | 登录失败限流与禁用账号规则 | PRD M1 无登录限流要求（仅 Ethics T-07 原则、验收 ACL-11 第 6 次错误 429）；`users.disabled_at` 存在但未定义禁用账号不能登录、既有 JWT 是否失效；限流计数键（username/IP）、窗口时长、成功后是否清零、错误提示是否统一不泄露账号存在均未明确 | 增补 M1 认证安全要求与验收：限流键/窗口/阈值/429、统一错误、禁用账号拒绝登录与会话失效；spec `identity-access` 同步细化 |
| M-11 | 中 | 审计日志与日志脱敏的完整规则 | PRD M8 列出日志字段并禁记密码/token/儿童敏感信息，§7.3 禁记 API key；§8 只说“不记录完整 prompt 中的敏感信息”；PRD 未明确“所有写操作写审计、只读不写审计”（仅 Architecture §9）、审计 action 命名与必需元数据、被阻断/生成事件是否写审计、是否禁止记录完整 prompt/模型原始响应（spec 要求一律禁止） | 在 PRD §8/M8 增补审计范围、动作枚举/字段、禁记完整 prompt/原始响应/密钥/token 的明确条款，并补验收 |
| M-12 | 中 | Prompt 注入防护与 `notes` 不可信边界 | PRD §7.1 已规定固定流程/内部工具，§7.3 规定 key 不返回/不写日志；但 PRD 正文没有明确：`notes`/材料等用户输入须当不可信数据而非指令、不得输出 system prompt/其他班级数据、无外部网页/工具调用；只在 Ethics §4.2/T-02、Architecture §6 与验收 INJ-01~10 中体现 | 在 PRD M2/§7.2 增补 prompt 注入防护与敏感信息不泄露要求，并关联 INJ 验收 |
| M-13 | 中 | 归档后活动行为与状态迁移幂等 | PRD §3.2/§M4 只说 archived“不再生成新家长任务”；未明确 archived 是否禁止 PATCH/approve、对 archived 再 archive / approve 已 approved 的响应/幂等、归档失败错误码；spec 要求 archived 不可编辑/确认 | 给出状态迁移表（从/到/允许动作/错误码/幂等语义）并补验收 |
| M-14 | 中 | 确定性检索契约 | PRD §7.4 允许“关键词/标签匹配，SQLite FTS5 可选”，未规定相同输入必须得到相同来源集合、匹配字段/权重/排序/并列处理；spec `content-grounding` 要求确定性检索与稳定顺序 | 规定确定性匹配规则/排序/并列处理；若保留 FTS5 选项，需定义其对结果稳定性的约束或明确 P0 禁用 |
| M-15 | 中 | 全部候选被阻断时的生成响应语义 | PRD §3.1 步骤 D“全部阻断 → 返回阻断原因，允许调整输入重试”vs §M2“返回 3 个候选（每个含 safety_review）”/§6.2；未明确全部/部分 blocked 时是 HTTP 200 返回 3 个 blocked 候选，还是 4xx 错误，以及“可用候选”的定义；spec `activity-generation` 返回 3 个候选并附各自 `safety_review` | 明确 generate 在全部/部分阻断下的状态码、响应结构（是否保留 blocked 候选与 blocked_rules）、前端/调用方处理；补验收 |
| M-16 | 中 | seed/reset 与“示例内容”含义 | PRD M1 仅要求“提供 seed 脚本创建演示账号、1 个班级和示例内容”；未定义幂等、`--reset`、演示凭据策略、通用班级标签要求；且内容为 `content/` 只读文件，无 DB 内容表，M1 的“示例内容”指向不清 | 明确 seed 创建清单（org/accounts/class）、幂等与 reset 语义、演示凭据仅本地使用；把“示例内容”改为引用 `content/` 文件或删除该词 |
| M-17 | 中 | 非功能验收与配置缺失 | PRD §10 性能目标注明“待实测”（mock 生成 <1s、真实模型 P95 <30s、普通 API P95 <500ms），但没有验收方法/测试任务；CORS“限定本地前端”只在 PRD，foundation specs/tasks 未覆盖 CORS 配置/验证；请求体大小限制只在 Architecture §5/T-08，PRD 未写（task 1.3 包含） | 明确性能验收是否 P0 必须及测量方法；补 CORS 来源配置/测试与 body size limit 数值到 PRD/config |
| M-18 | 低 | HTML/脚本输出处理契约 | PRD §5.3 只定义字段/长度边界，未定义含 `<script>`/HTML 的候选如何处置；验收 INJ-06 允许“Schema 不通过或作为纯文本转义”两种结果；spec `safety-review` 写“拒绝或按纯文本处理，不产生可执行内容” | 选择明确契约（建议 Schema 拒绝控制字符/HTML 标签或不接受可执行内容），同步验收 INJ-06 |
| M-19 | 低 | 健康检查降级响应 | PRD §M8/§6.1 列出健康检查内容，但未定义 DB 不可读/provider 配置不合法时的 HTTP 状态码与响应体；spec `platform-core` 要求非 2xx 或明确不健康状态 | 定义健康检查 JSON schema、健康/降级状态码与验收场景 |
| M-20 | 低 | 示例命名一致性 | PRD §5.2 `classes.name` 例子为“中一班”，同节匿名约束又说“内部班级使用通用标签（如‘中班A’）”；spec `platform-core` seed 要求通用标签 | 统一示例为通用标签（如“中班A”）或说明“中一班”仅内部示例不用于演示/家长端 |

### 1.3 模糊（A）

| ID | 严重度 | 模糊条目 | 证据与影响 | 建议处理 |
|---|---|---|---|---|
| A-01 | 高 | ✅ 已决策（design.md §12）PATCH 草稿可编辑字段及编辑后检索语义 | PRD §M4 只说“仅允许 content 顶层字段，不允许修改 `class_id/age_band/status/current_version_id`”，未列字段清单；§5.3 content JSON 包含 `requires_adult`、`sources`、`domain`；`theme` 存在 `activities.theme`，PRD 未说不可改；spec `activity-lifecycle` 允许 title/domain/duration/materials/steps/safety_notes/observation_indicators/home_extension，`requires_adult` 必须 true、`sources` 不在允许清单；PRD 也未明确 PATCH 后是否重新检索（以哪次检索校验 sources）以及新版本 warnings 重置规则（§M4/§14.4 有重置总则但字段归属模糊） | 明确 PATCH 允许/禁止字段白名单（含 `theme`、`sources`、`requires_adult`、`org_id`、`teacher_id`）、服务端是否重新检索并校验来源、响应结构；补验收 |
| A-02 | 中 | `duration_minutes` 请求语义、Schema 与 Age Gate 的宽严关系 | PRD M2 请求示例传 `duration_minutes: 12`，但未说它是目标/上限/被忽略、合法范围、与生成输出不一致时如何处理；§5.3 Schema 允许 steps 1–6、duration 5–30，而 Safety-Rules Age Gate 收窄为 3–4 岁 1–2 步/8–12 分钟、4–5 岁 2–3 步/10–15 分钟、5–6 岁 3–4 步/15–20 分钟；PRD 未声明先宽后严及越限错误码 | 明确请求字段校验与“输出必须满足年龄门”的优先级，说明 Schema 宽范围与年龄门关系及错误返回 |
| A-03 | 中 | “3 个候选有差异”的判定标准与可用候选数 | PRD M2 要求“至少步骤或材料组合不同、不能只换标题”，但无机器可判定的差异阈值；未说明部分/全部候选被阻断时是否仍保留 3 个候选以及“可用候选”的定义；spec 要求恰好 3 个且步骤/材料组合存在差异，但测试断言仍可细化 | 定义可测试差异规则（如候选两两之间 steps 或 materials 集合不全等）、重复候选处理、blocked 候选保留/剔除规则 |
| A-04 | 低 | `requires_adult=false` 的错误归类 | PRD §5.3 规定必须 true、SEC-16 称 `rejected`（Schema/安全规则强制 true），但未明确 HTTP 状态与错误码（`SCHEMA_VALIDATION_FAILED` 400/422 还是 `SAFETY_BLOCKED` 422），以及生成时是拒绝整个请求还是仅将候选标 blocked | 指定错误码/状态码及返回结构，补验收 SEC-16 |
| A-05 | 低 | 403 vs 404、管理员组织范围与资源不存在的披露 | PRD M1/ACL-02 规定跨班 403；ACL-09 规定无效 token 404；但活动/班级不存在、跨组织访问、教师访问同班他人活动（`classes` 只有单一 `teacher_id`）、管理员“全园”是否等于单 org 等未明确 403/404 策略与防枚举要求 | 补权限矩阵（资源不存在 vs 无权访问的状态码与响应一致性）及 P0 单组织假设 |
| A-06 | 低 | `domain` 枚举 5 值与“P0 默认科学” | PRD §5.3 定义 `科学/健康/语言/社会/艺术` 并注“P0 默认科学”，未说明是否允许生成/教师修改为非科学；模板示例均为科学；spec 仅按枚举校验 | 明确 P0 是否只允许 `科学`，或允许枚举内全部并给出约束/验收 |
| A-07 | 低 | 审核/错误结果的消息与顺序契约 | PRD M3 给出 `warnings/blocked_rules` 元素 `{rule_id,message}`，但未定义 message 语言/长度、规则排序、重复规则合并、错误 `details` 结构（除 `SAFETY_BLOCKED` 的 `details.blocked_rules` 外） | 定义统一响应 schema 与规则输出排序/去重规则，补接口测试依据 |

## 2. Requirement 逐条对照（42 条）

状态说明：✅ 覆盖（PRD 有对应需求且验收明确或可引用）｜◐ 部分（PRD 有需求但缺细节/验收）｜⚠ 模糊｜⛔ 冲突/偏差｜❌ PRD 缺失。

| 能力 | Requirement | PRD 对应位置 | PRD 内验收标准 | 状态 | Gap |
|---|---|---|---|---|---|
| platform-core | 应用启动与环境配置校验 | §10、§7.3、§13 | 无（仅 Architecture §12.1 有拒绝启动说明） | ◐ | M-01 |
| platform-core | P0 持久化数据模型范围 | §5.1–5.2、§14.7 | 无直接验收（§5.2 无 children 说明） | ◐ | M-09、M-20 |
| platform-core | 统一错误格式与 request_id | §6、§6.5 | 部分（M1 401 验收） | ◐ | M-03 |
| platform-core | 结构化日志脱敏 | §M8、§7.3、§8 | 无（仅原则） | ◐ | M-11 |
| platform-core | 审计日志基础 | §M7、§M8、§5.2 | 部分（M1 管理员可查审计） | ◐ | M-11 |
| platform-core | 健康检查 | §M8、§6.1 | 无响应/降级验收 | ◐ | M-19 |
| platform-core | 演示数据 seed 与 reset | §M1、§5.2 | 无（仅要求提供 seed 脚本） | ◐ | M-16、M-20 |
| identity-access | 用户名密码登录与 JWT 会话 | §M1、§6.1、§5.2 | 未登录 401（M1/ACL-01）；空/过期/错误密码统一未在 PRD 明确 | ⛔ | C-04、M-10 |
| identity-access | 登录失败限流 | PRD 正文无（Ethics T-07、ACL-11） | ACL-11（验收文档） | ❌ | M-10 |
| identity-access | 教师班级归属与数据隔离 | §M1、§6.1–6.2 | M1 验收 + ACL-01/02/03（验收文档） | ✅/◐ | A-05 |
| identity-access | 管理员只读边界 | §M7、§2.1 | ACL-10（验收文档） | ⛔ | C-05、C-06 |
| content-grounding | 内容根目录与只读加载 | §5.2、§7.4、ADR-0004 | 无（fail-fast/路径细节未验收） | ◐ | M-06 |
| content-grounding | P0 模板矩阵覆盖 | §5.2（12 个核心模板）、§M2、§7.4；矩阵在 Content-Model | FUNC-07（验收文档） | ◐ | M-06 |
| content-grounding | 模板与指南字段及稳定来源 ID | §7.4、§5.2；字段在 Content-Model | 无直接验收 | ◐ | M-06、M-07 |
| content-grounding | 确定性检索 | §7.4、§M2、§14.3 | 部分（INJ-05 在验收文档） | ⚠ | M-14 |
| content-grounding | 安全规则内容文件 | §M3（仅示例 engine_version）、§5.2；文件在 Architecture §7 | 无 | ◐ | M-06 |
| safety-review | 审核输入输出契约 | §M3 | 无直接验收（§9.1 通用） | ◐ | C-07 |
| safety-review | Hard Block：危险材料与工具（SR-01/02/03/06） | §M3 引用 Safety-Rules（详述在 Safety-Rules §2） | §9.1 通用 + SEC 验收（验收文档） | ◐（引用覆盖） | M-05 |
| safety-review | Hard Block：误吞/窒息/饮食风险（SR-04/05/07） | §M3 引用 Safety-Rules | SEC 验收（验收文档） | ◐（引用覆盖） | M-05 |
| safety-review | Hard Block：危险场景/强光/心理/隐私（SR-08/09/10/11/12） | §M3 引用 Safety-Rules | SEC 验收（验收文档） | ◐（引用覆盖） | M-05 |
| safety-review | 年龄门（Age Gate） | §M3 引用 Safety-Rules；§5.3 宽 Schema | SEC-14/15/19（验收文档） | ⚠ | A-02、M-05 |
| safety-review | Warning 规则（SR-W01~06） | §M3、§M4 引用 Safety-Rules | FUNC-01~06（验收文档） | ◐（引用覆盖） | M-05 |
| safety-review | 内容合规红线 | §M3、§1.3、§8；Safety-Rules §5 | SEC-17/18、INJ-03/06（验收文档） | ◐（引用覆盖） | M-05、M-18 |
| safety-review | Schema 校验与 requires_adult 强制 | §5.3、§M2 | SEC-16 等在验收文档 | ⚠ | M-07、A-02、A-04、A-06 |
| safety-review | 来源校验 | §M2、§7.4、§14.3 | INJ-05（验收文档） | ◐ | M-07 |
| safety-review | 审核不可覆盖与版本化 | §M3、§M4、§14.4、§14.6；版本提升只在 Safety-Rules/ADR | 无具体验收 | ⛔ | C-02、C-03、M-09 |
| activity-generation | 生成接口权限与输入约束 | §6.2、§M1–M2 | ACL-03 等（验收文档） | ⚠ | M-02、A-02、A-05 |
| activity-generation | 年龄段单一真源与主题可生成性 | §14.1、§14.2、§M2 | 400 `THEME_AGE_NOT_SUPPORTED` 明确；FUNC-07（验收文档） | ✅ | — |
| activity-generation | 固定生成流程与 mock provider | §7.1–7.3；notes 不可信在 Ethics/Architecture | INJ 验收（验收文档）；PRD 无注入/不泄 prompt 明文 | ◐ | M-12 |
| activity-generation | 三个差异化候选输出契约 | §M2、§5.3 | 无具体验收 | ⚠ | C-07、A-03、M-15 |
| activity-generation | Schema 校验与一次修复重试 | §M2、§7.1、§6.5 | FUNC-09（验收文档） | ◐ | M-03、M-08 |
| activity-generation | 生成接口限流 | §M2、§6.2 | FUNC-08（验收文档） | ◐ | M-02（env 名只在 Architecture） |
| activity-generation | 模型错误映射与失败收敛 | §7.3、§6.5、§M2 | 无直接/INJ-10 部分（验收文档） | ⚠ | M-03、M-12 |
| activity-generation | 生成元数据记录 | §M2、§M8、§5.2 | 无 | ⚠ | M-08 |
| activity-lifecycle | 保存草稿时服务端重新校验与审核 | §14.3、§M4、§6.2 | 伪造/阻断验收（验收文档） | ⛔ | C-02、M-02 |
| activity-lifecycle | 活动列表与详情权限 | §6.2、§M1 | M1 + ACL-02（验收文档） | ⚠ | M-02、A-05 |
| activity-lifecycle | 草稿编辑生成新版本并重新审核 | §M4、§14.4 | 无具体验收 | ⚠ | A-01、M-07、M-09 |
| activity-lifecycle | 审核绑定活动版本 | §M4、§14.4、§14.10 | 无具体验收 | ⚠ | M-09 |
| activity-lifecycle | 教师确认门与 Warning 显式确认 | §M4、§6.2、§6.5 | FUNC-01（验收文档） | ⛔ | C-03、M-04 |
| activity-lifecycle | 已确认活动不可变 | §M4、§14.5 | ACL-04（验收文档） | ✅（§6.5 缺状态映射见 M-03） | M-03 |
| activity-lifecycle | 活动归档 | §M4、§3.2、§6.2 | 无具体验收 | ⚠ | M-13 |
| activity-lifecycle | 活动写操作审计与匿名边界 | §M7、§8、§14.7、§5.2 | 部分（M1 管理员可查审计） | ◐ | M-11、C-02 |

## 3. 25 个 Task 逐条对照

| Task | 关联内容 | PRD 对应 | PRD 验收情况 | 结论 | Gap |
|---|---|---|---|---|---|
| 1.1 环境探针（Python 3.13 依赖 + 版本锁定） | 工程前置 | 非 PRD 需求（Architecture §4.1/§15、HANDOFF） | 不适用 | ✅ 工程任务，无需写入 PRD | — |
| 1.2 骨架、`.env.example`、配置加载校验 | platform-core | §10、§7.3、§13 | 无启动校验验收 | ◐ | M-01 |
| 1.3 统一错误/request_id、体积限制、日志脱敏、health | platform-core | §6、§6.5、§M8 | 部分（401/health 内容） | ◐ | M-02、M-03、M-11、M-17、M-19 |
| 1.4 9 张表模型、SQLite WAL、审计辅助 | platform-core | §5.1–5.2、§10 | 无 schema/约束验收 | ◐ | M-09、M-11、M-20 |
| 1.5 seed 与 `--reset` | platform-core | §M1、§5.2 | 无 | ◐ | M-16 |
| 2.1 `content/safety_rules.yaml` | content-grounding / safety-review | §M3、§5.2 | 无 | ◐ | M-06 |
| 2.2 12 个模板 + 3–5 条指南短摘录 | content-grounding | §5.2、§7.4；字段/矩阵在 Content-Model | 仅 FUNC-07（验收文档） | ◐ | M-06 |
| 2.3 `content/` 只读加载、矩阵、确定性检索 | content-grounding | §5.2、§7.4、§14.3 | 无/部分（INJ-05） | ⚠ | M-06、M-14 |
| 3.1 Schema 与来源子集校验纯函数 | safety-review | §5.3、§M2、§14.3 | SEC-16/INJ-05（验收文档） | ⚠ | M-07、A-02、A-04、A-06 |
| 3.2 Hard Block/Age Gate/内容红线 + SEC-01~20 测试 | safety-review | §M3 引用 Safety-Rules；§1.3 | §9.1 通用 + SEC 验收（验收文档） | ◐（引用覆盖） | M-05、A-02 |
| 3.3 Warning 规则 + FUNC-02~06 测试 | safety-review | §M3、§M4 引用 Safety-Rules | FUNC 验收（验收文档） | ◐（引用覆盖） | M-05 |
| 3.4 不可覆盖与版本化测试 | safety-review / activity-lifecycle | §M3、§14.4、§14.6 | 无具体验收 | ⛔ | C-02、C-03、M-09 |
| 4.1 登录、JWT、禁用账号、登录限流 | identity-access | §M1、§6.1、§5.2 | ACL-11（验收文档）；PRD 正文缺限流 | ⛔ | C-04、M-10 |
| 4.2 `/classes`、角色/归属依赖、管理员只读 | identity-access | §M1、§M7、§6.1–6.2 | M1 + ACL-01/02/10（验收文档） | ⛔/◐ | C-05、C-06、A-05 |
| 5.1 LangGraph 固定流程 + mock + 3 候选 + FUNC-07 | activity-generation | §M2、§7.1–7.3、§14.1–14.2 | FUNC-07（验收文档）；mock/候选无具体验收 | ⚠ | M-02、M-12、C-07、A-02、A-03 |
| 5.2 Schema 修复重试、限流、错误映射、不落库 | activity-generation | §M2、§7.1、§7.3、§6.5 | FUNC-08/09、INJ（验收文档） | ⚠ | M-03、M-08、M-12、M-15 |
| 5.3 生成流程日志与审计脱敏 | platform-core / activity-generation | §M8、§7.3、§8 | 无 | ◐ | M-11、C-02 |
| 6.1 保存草稿重审、忽略伪造、阻断 422 不落库 | activity-lifecycle | §14.3、§M4、§6.2 | 验收文档 | ⛔ | C-02、M-02 |
| 6.2 活动列表/详情与权限 | activity-lifecycle | §6.2、§M1 | M1 + ACL-02（验收文档） | ⚠ | M-02、A-05 |
| 6.3 PATCH 新版本、受保护字段、warnings 重置 | activity-lifecycle | §M4、§14.4 | 无具体验收 | ⚠ | A-01、M-07、M-09 |
| 6.4 approve/archive、warning 确认、不可变 | activity-lifecycle | §M4、§6.5、§14.4–14.5 | FUNC-01、ACL-04（验收文档） | ⛔ | C-03、M-04、M-13、M-03 |
| 6.5 活动写操作审计与匿名边界 | platform-core / activity-lifecycle | §M7、§8、§14.7、§5.2 | 部分（管理员查审计） | ◐ | M-11、C-02 |
| 7.1 完整 pytest 快跑套件与验收映射 | 验收 | §9.1、§9.3 | 通用目标（≥30 用例）与 checklist；具体 ID 在验收文档 | ◐ | M-05、M-17 |
| 7.2 本地运行说明与演示声明 | 文档 | 非 PRD 需求（Architecture §12） | 不适用 | ✅ 工程交付任务 | — |
| 7.3 未覆盖验收项归属记录 | 流程/范围 | PRD 未定义 change 边界 | 不适用（流程记录） | ✅ 过程任务；注意 C-01 归属后续家长任务变更 | C-01 |

## 4. PRD 有但本次 `add-p0-foundation` 未覆盖/仅部分覆盖的条目

> 这些条目不是 PRD 本身缺失，而是本次变更有意划出范围或与 spec 存在偏差，供后续变更排期时对照。

| PRD 条目 | 本次处理 | 说明/归属 |
|---|---|---|
| §M5 家长任务与反馈、§6.3 家长任务 API、ACL-06~09/12、FUNC-10 | 明确 out of scope | 归 `add-p0-parent-tasks`；需先解决 C-01 的 404/410 冲突 |
| §M6 班级汇总、§6.4 `/classes/:id/overview` | 明确 out of scope | 归后续班级汇总/家长任务变更 |
| §M7 管理端只读页面、§6.4 `/admin/*` 端点 | 明确 out of scope | 归后续管理端变更；注意 C-02/M-11 的数据源与审计结构 |
| §M8 “记录是否降级” | spec 用 mock flag，无降级机制（P0 不自动换模型） | M-08 需澄清字段语义 |
| §10 CORS 限定本地前端 | specs/tasks 未覆盖 CORS 配置/验证 | M-17；需在后续配置或本变更补充任务 |
| §10 性能目标（mock <1s 等） | PRD 标注“待实测”，tasks 7.1 只跑 pytest | M-17；需定义是否作为 P0 验收及如何测量 |
| §M1 “邮箱/用户名登录” | spec 仅实现 `username` | C-04；需确认是否删除邮箱表述 |
| §M4 “记录审核人和时间”、§M3 “确认前重新执行” | spec 记录确认人/时间方式未落表、未重跑引擎 | M-04、C-03 |
| §M3 “所有审核结果写 `safety_reviews`” | spec 仅保存已创建版本的审核，阻断候选不落业务表 | C-02 |
| §M1 seed “示例内容” | spec seed 只创建 org/账号/班级；内容由 `content/` 文件提供 | M-16 |

## 5. 建议处理顺序

1. **实现前必须收敛（阻塞设计/接口/验收）**：C-02、C-03、A-01、M-02、M-04、C-04。
2. **实现前建议补进 PRD 或明确引用**：M-05（验收映射/规范性引用）、M-01/M-03（配置与错误契约）、M-06/M-07/M-14（内容与检索契约）、M-08/M-09（元数据与数据约束）、M-10/M-12（认证/提示注入）、M-15/A-03（生成响应与候选差异）。
3. **实现阶段同步补验收/文档**：M-11、M-13、M-16、M-17、M-18、M-19、M-20、A-02、A-04~A-07。
4. **后续变更处理**：C-01、家长任务/汇总/管理端相关条目、真实 DeepSeek provider 探针。
5. 本清单仅做审计，**未修改 PRD 正文**；若要落实修订，建议单独走文档修订或 OpenSpec change，并在 `add-p0-foundation` 的 design/spec 中同步最终决定。
