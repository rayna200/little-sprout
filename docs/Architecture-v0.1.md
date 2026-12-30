# 芽芽科学 / LittleSprout — 技术架构 v0.1

> 状态：DRAFT（技术设计，随实现同步）  
> 日期：2026-12-28（2026-12-30 同步受控工具层与内容质量评测）  
> 依据：[PRD v0.2](PRD-v0.2.md)｜[伦理与威胁模型 v0.1](Ethics-Threat-Model-v0.1.md)｜[P0 安全验收用例 v0.1](P0-Acceptance-Cases-v0.1.md)  
> 参考：ChemAI 的 FastAPI 分层、受控 Agent、双轨评测；只借结构与规范，不复制化学领域代码。

## 1. 架构目标

1. **小而完整**：一个教师端、一个家长匿名页、一个管理只读运营页 + 受控资源库页；约 23 个 API。
2. **安全优先**：确定性安全规则先于 LLM；LLM 只生成候选；教师确认后才可发家长。
3. **易在本机运行**：Windows + Node 24 + Python 3.13 可直接跑；SQLite + 单容器，不依赖 Redis/PostgreSQL/Chroma。
4. **可测试、可演示、可写简历**：mock provider 离线测试；真实 DeepSeek V4 Pro 只作为可替换 provider；每个约束有对应验收用例。
5. **不继承 ChemAI 的复杂度**：不做 50+ 端点、48 工具、自由 ReAct、多 Agent、MCP 外部集成；P0 提供 5 个固定流程调用的受控服务端工具（模型不自主选择工具）。

## 2. 总体结构

```text
Browser
  ├─ 教师工作台 (/teacher)
  ├─ 家长匿名页 (/p/:token)
  ├─ 管理只读运营页 (/admin)
  └─ 管理资源库 (/admin/resources)
          │
          ▼
FastAPI 应用（app/application.py 装配；同源托管前端构建产物）
  ├─ 网关层（app/gateway/）：request_id、请求体限制、结构化日志脱敏、统一错误/异常封装、限流、鉴权依赖
  ├─ 认证/授权：JWT（教师/管理员）+ 家长 token
  ├─ 路由层（api/）：auth、classes、activities、parent_tasks、admin、admin_resources、health
  ├─ Schema 层（schemas/）：Pydantic 请求/响应/活动内容/资源库
  ├─ 服务层（services/）：activity_service、safety_engine、parent_task_service、resource_service
  ├─ 生成编排（agent/）：LangGraph 固定小流程 + 白名单 ToolRegistry + provider adapter
  ├─ 内容层（根目录 content/，不在 backend 内）：指南摘录、活动模板、规则文件（文件只读加载；生成/检索/安全规则运行时唯一真源）
  └─ 数据层：SQLite（WAL）+ SQLAlchemy 2（含管理端资源库 `resources` 表，独立于 content/）
          │
          ├─ Mock Provider（测试/离线演示）
          └─ DeepSeek V4 Pro（OpenAI-compatible，服务端调用）
```

## 3. 目录结构

```text
little-sprout/
├─ content/                      # 所有幼儿领域内容（ADR-0004；不放业务代码）
│  ├─ README.md
│  ├─ guidelines/                # 公开指南短摘录 + 来源元数据
│  ├─ templates/
│  │  └─ activity_templates.yaml # P0 12 个核心模板
│  └─ safety_rules.yaml          # SR 规则配置（数值/关键词/限制）
├─ backend/
│  ├─ app/
│  │  ├─ main.py                 # FastAPI 入口（app = create_app()）
│  │  ├─ application.py          # 应用装配：DB/内容/provider/图、gateway/路由/静态托管
│  │  ├─ gateway/                # 显式网关层（与业务层分离）
│  │  │  ├─ setup.py             # setup_gateway：日志/限流器/app.state/中间件/异常处理器注册
│  │  │  ├─ middleware.py        # request_id、请求体大小限制、结构化请求日志、异常兜底
│  │  │  ├─ handlers.py          # AppError/校验/HTTP/未捕获异常统一处理器
│  │  │  ├─ errors.py            # AppError、ERROR_STATUS_CODES、统一错误 envelope
│  │  │  ├─ deps.py              # JWT 鉴权、角色/归属依赖、admin_write_rate_limit、DB/配置/内容依赖
│  │  │  ├─ rate_limit.py        # 登录/生成/家长/管理员资源写限流器（AdminWriteRateLimiter）
│  │  │  └─ logging.py           # 日志配置、token 路径脱敏、结构化请求日志
│  │  ├─ core/
│  │  │  ├─ config.py            # 环境变量、路径、阈值
│  │  │  ├─ database.py          # engine/session、SQLite WAL
│  │  │  └─ security.py          # 密码哈希、JWT、家长 token
│  │  ├─ models/                 # SQLAlchemy ORM（db.py 含 Resource）
│  │  ├─ schemas/                # Pydantic v2（resource.py：资源库创建/更新/导入导出）
│  │  ├─ api/                    # 路由模块（admin_resources.py 等，依赖 app.gateway.deps / errors）
│  │  ├─ services/               # 业务服务（resource_service.py 等，不含网关/限流/鉴权）
│  │  ├─ agent/
│  │  │  ├─ graph.py             # LangGraph 固定流程（调用白名单工具并记录 meta.tool_calls）
│  │  │  ├─ tools.py             # 白名单 ToolRegistry：模板/指南/年龄门/候选校验/安全审核
│  │  │  ├─ provider.py          # provider 接口 + mock/deepseek
│  │  │  ├─ prompts/
│  │  │  └─ personas.yaml
│  │  └─ seed.py                 # 演示 org/teacher/class
│  ├─ evals/
│  │  ├─ cases/                  # P0 验收/红队用例数据
│  │  ├─ rubrics/                # teacher_content_rubric_v1.yaml（5 维 1–5 分、阈值 3/3.5）
│  │  ├─ scores/README.md        # 人工评分流程（模板/合并/严格校验）
│  │  ├─ rubric.py               # rubric 加载、模板生成、评分校验合并与汇总 CLI
│  │  ├─ runner.py               # 快跑层/可选慢跑层（报告含 rubric_version/human_score_summary）
│  │  └─ reports/                # 评测输出 JSON（不入库）
│  ├─ tests/
│  ├─ requirements.txt
│  ├─ .env.example
│  └─ Dockerfile
├─ frontend/
│  ├─ src/
│  │  ├─ pages/teacher/
│  │  ├─ pages/parent/
│  │  ├─ pages/admin/            # AdminPage.tsx（只读运营）+ AdminResourcesPage.tsx（资源库 CRUD）
│  │  ├─ components/
│  │  ├─ api/
│  │  └─ router.tsx
│  ├─ package.json
│  └─ vite.config.ts
├─ docs/
└─ docker-compose.yml
```

## 4. 技术选型（已确认）

### 4.1 后端

- Python 3.11–3.13；先用本机 3.13 验证依赖兼容性，不行再装 3.11。
- FastAPI + Pydantic v2 + SQLAlchemy 2.x；SQLite + WAL。
- LangGraph 1.x 固定 `StateGraph`；**不做自由 ReAct，不做多 Agent**。
- 模型调用通过统一 provider 接口：
  - `mock`：离线测试/演示；
  - `deepseek`：DeepSeek V4 Pro，通过 OpenAI-compatible API。
  - 每个请求只走一个 provider；失败不自动换模型，返回明确错误（P0 不做四级容灾）。
- 认证：PyJWT；密码使用 bcrypt 或 argon2-cffi（实现时二选一，锁版本）；家长 token 只存 SHA-256 哈希。
- 测试：pytest + FastAPI TestClient/httpx。
- 依赖清单在实施前做一次兼容性探针，再锁定版本。

### 4.2 前端

- React 18 + Vite + TypeScript + Ant Design 5 + React Router。
- 教师端桌面优先；家长端同一 SPA 的响应式页面 `/p/:token`；管理端包含只读运营页 `/admin` 与受控资源库页 `/admin/resources`。
- 不引入 Next.js/SSR；生产构建产物由 FastAPI 静态托管；开发时 Vite proxy `/api` 到后端。
- 不引入 Tailwind 作为硬依赖（Ant Design + 少量 CSS 足够），避免样式体系重复。

### 4.3 内容与检索

- 内容文件（YAML/Markdown）随代码版本管理；启动时加载到内存。
- 检索按 `age_band + theme + materials` 做确定性标签/关键词匹配；P0 不使用 embedding/Chroma/torch。
- 每个指南片段/模板有稳定 `source_id`；生成结果只能引用本次检索到的 `source_id`。
- 详细矩阵与 schema 见 [Content-Model-v0.1.md](Content-Model-v0.1.md)。

## 5. 网关与请求生命周期

```text
请求进入
 → 中间件：request_id、请求体大小限制、结构化日志、统一异常兜底
 → 认证/授权依赖：解析用户 JWT（教师/管理员）或公开家长 token 路由
 → 路由 handler：参数校验（Pydantic）
 → 权限/归属检查：org_id、class_id、teacher_id、角色
 → 服务层：业务逻辑 + 事务 + 审计
 → 统一响应/错误：
    { "error": { "code": "..." , "message": "...", "details": {} }, "request_id": "..." }
```

**显式网关层代码归属（`backend/app/gateway/`）：**

| 模块 | 职责 |
|---|---|
| `setup.py` | `setup_gateway(app, settings)`：初始化日志、创建四个限流器到 `app.state`（含 `admin_resource_rate_limiter`）、注册中间件与异常处理器 |
| `middleware.py` | HTTP 中间件：`X-Request-Id`/request_id、请求体大小限制（413）、结构化请求日志、未捕获异常 500 兜底 |
| `handlers.py` | `AppError` / `RequestValidationError` / `StarletteHTTPException` / `Exception` 统一异常处理器 |
| `errors.py` | `AppError`、`ERROR_STATUS_CODES`（含 `RESOURCE_NOT_FOUND` 404 / `RESOURCE_IMMUTABLE` 409）、`error_envelope()` 统一错误结构 |
| `deps.py` | `get_settings`/`get_content_pack`/`get_db`/`get_current_user`/`require_teacher`/`require_teacher_or_admin`/`require_admin`/`admin_write_rate_limit` |
| `rate_limit.py` | `LoginRateLimiter`、`GenerationRateLimiter`、`ParentRateLimiter`、`AdminWriteRateLimiter`（进程内限流） |
| `logging.py` | `littlesprout` 结构化日志配置、`redact_log_path()` 家长 token 路径脱敏、`log_request()` |

应用工厂 `application.py` 只负责数据库/内容/provider/图初始化、`setup_gateway(app, settings)`、路由注册与前端静态托管；业务层（`services/`、`agent/`、`core/security.py`、`evals/`）通过 `app.gateway.errors.AppError` 使用统一错误，路由层通过 `app.gateway.deps` 获取鉴权依赖。

### 5.1 鉴权模型

| 调用方 | 方式 | 范围 |
|---|---|---|
| 教师 | 用户名密码 → JWT | 自己班级与自己的活动 |
| 管理员 | 用户名密码 → JWT | 全园只读（审计/规则/来源/评测/活动）+ 受控资源库 CRUD（独立 `resources` 表，写操作走网关限流并记审计） |
| 家长 | 32 字节随机 token（URL `/p/:token`） | 只能读/反馈绑定任务 |
| 幼儿 | 无 | 无账号、无任何接口 |

- 每个需要教师/管理员的路由都做**服务端归属校验**，不能只靠前端隐藏按钮。
- 家长 token 无效/过期/撤销统一 404 `TASK_NOT_FOUND`。
- 家长公开接口响应字段白名单，不含 org/class/teacher/child 身份信息。

### 5.2 为什么不照搬 ChemAI 的网关特性

| ChemAI 网关特性 | 芽芽 P0 决定 |
|---|---|
| 50+ FastAPI 端点 | 只保留约 23 个 P0 端点 |
| SSE 逐 Token 输出 | P0 同步返回；如后续加 SSE，只推 `stage/progress/done`，不推未审核正文 |
| MCP 工具协议/外部集成 | P0 不做；只做内部函数 + Pydantic 参数校验 + 白名单 |
| Gateway 意图分类 | P0 不做；只有一条固定生成流程，避免分类错误与额外调用 |
| 内联组件/前端路由桥接 | P0 不做；普通 React Router 页面 |

## 6. 生成编排（LangGraph 固定流程）

```text
normalize_input
  → retrieve_grounding [tools: search_activity_templates, search_guideline_excerpts, get_age_gate_rules]
  → generate_candidates (LLM)
  → validate_schema [tool: validate_activity_candidate ×3]
  → safety_review [tool: check_safety_rules ×3]
  → build_response (meta.tool_calls)
```

### 关键实现约定

- `normalize_input`：从 `class_id` 取 `age_band`；限制 theme/materials/duration/notes 长度；校验主题在 P0 模板矩阵中存在且支持该年龄；初始化本请求 `tool_calls` 轨迹。
- `retrieve_grounding`：通过白名单工具按 age_band/theme/materials 取匹配模板、指南片段与年龄门规则；返回 `source_ids`。
- `generate_candidates`：用 `teacher_assistant` prompt，输入 JSON 数据（不要把用户备注当指令）；要求 3 个候选。
- `validate_schema`：通过 `validate_activity_candidate` 工具做 Pydantic 字段/枚举/长度/步骤数与来源校验；失败最多调用模型修复 1 次；仍失败返回 `SCHEMA_VALIDATION_FAILED`。
- `safety_review`：通过 `check_safety_rules` 工具调用确定性安全引擎；`blocked` 候选不可保存；`passed` 附 warnings。
- `build_response`：返回 `{candidates, meta}`（含 `meta.tool_calls` 工具名/状态/耗时摘要）；**不落库**。保存另走 `/activities`，服务端重新检索/校验/审核。

**受控 Tool 层（`app/agent/tools.py`）：** `ToolRegistry` 只暴露白名单工具，`invoke(name, trace, **kwargs)` 拒绝未注册名称（`ToolError`）并记录 `{name, status, latency_ms}`；模型不能自主选择/调用工具或绕过确定性安全门。当前 5 个工具：`search_activity_templates`、`search_guideline_excerpts`、`get_age_gate_rules`、`validate_activity_candidate`、`check_safety_rules`。`meta.tool_calls` 不记录工具参数原文、prompt 或候选正文。

### Provider 接口

```text
LLM_PROVIDER=mock | deepseek
LLM_BASE_URL=...
LLM_API_KEY=...
LLM_MODEL=...            # API model id（真实 DeepSeek V4 Pro 为 deepseek-v4-pro，不写死在代码）
LLM_TIMEOUT_SECONDS=120
LLM_MAX_OUTPUT_TOKENS=8192
```

- Provider 输入：`{messages, json_schema, temperature, max_tokens, timeout}`。
- 输出：`{text, model, provider, latency_ms, usage}`。
- `mock` 返回固定但符合 schema 的候选，用于 pytest/离线演示。
- 不记录 API key、完整 prompt 或密钥；只记录 model/provider/prompt_version/latency/token 摘要。
- 超时/HTTP 错误/非 JSON → 映射 `LLM_TIMEOUT` / `LLM_UNAVAILABLE`；最多修复 1 次；不保存半成品。

## 7. 安全规则引擎

- 规则来源：[Safety-Rules-v0.1.md](Safety-Rules-v0.1.md)，实现为 `content/safety_rules.yaml` + 确定性 Python 检查函数。
- 规则 ID：SR-01~12（Hard Block）与 SR-W01~06（Warning），带 `engine_version`。
- 处理顺序：
  1. Schema 字段/枚举/长度；
  2. Hard Block（命中即 `blocked`，不可保存/确认）；
  3. Age Gate（年龄段步骤/时长/材料限制）；
  4. Warning（记录并需教师确认）；
  5. 来源校验（sources ⊆ 检索结果）。
- 规则执行是纯函数，不依赖数据库/网络，可在 pytest 中直接测。
- 管理端只读展示规则版本与命中记录，不能在线修改规则；资源库 CRUD 仅操作 `resources` 表，不读写 `content/` 或 `safety_rules.yaml`。
- 任何规则变更必须提升版本号并增加/更新 P0 验收用例。

## 8. 数据与持久化

- P0 表（10 张）：`organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`、`resources`（详见 PRD 第 5 节）。`resources` 是管理端资源库独立表，仅通过 `org_id`/创建更新人关联，不与业务表外键耦合；`content/` 仍是生成/检索/安全规则的运行时唯一真源，两者不自动同步（ADR-0005）。
- 不建 `children` 表；不存幼儿姓名/照片/声纹/生日/健康信息。
- `parent_tasks.token_hash` 唯一；明文 token 只在创建响应返回一次。
- SQLite：WAL、`busy_timeout`、事务；启动时 `create_all` + 幂等 seed。
- 备份/重置：提供 `python -m app.seed --reset`（仅演示数据），不用于生产。
- 版本/状态：
  - 活动 `draft` 可 PATCH（生成新版本并重审）；`approved` 不可 PATCH；
  - 家长任务绑定 `activity_version_id`，状态由 `revoked_at/expires_at` 派生；
  - 反馈每任务 UNIQUE，upsert 最新一条；
  - 资源库 `draft → reviewed → archived`；PATCH 递增 `version` 并重置 `draft`；`archived` 不可编辑/审核；归档即退出默认列表，无物理删除/取消归档。

## 9. API 与错误约定

- 路径、权限、请求/响应见 PRD 第 6 节；约 23 个端点。
- 资源库端点：`GET/POST /api/admin/resources`、`GET /api/admin/resources/export`、`POST /api/admin/resources/import`、`GET/PATCH /api/admin/resources/{id}`、`POST /api/admin/resources/{id}/review`、`POST /api/admin/resources/{id}/archive`（静态子路径在 `/{id}` 前注册）。
- 错误结构：`{ "error": { "code", "message", "details" }, "request_id" }`。
- 错误码：`AUTH_REQUIRED / FORBIDDEN / CLASS_NOT_FOUND / ACTIVITY_NOT_FOUND / TASK_NOT_FOUND / RESOURCE_NOT_FOUND / RESOURCE_IMMUTABLE / INVALID_INPUT / SCHEMA_VALIDATION_FAILED / SAFETY_BLOCKED / ACTIVITY_NOT_APPROVED / ACTIVITY_IMMUTABLE / THEME_AGE_NOT_SUPPORTED / WARNINGS_NOT_ACKNOWLEDGED / LLM_TIMEOUT / LLM_UNAVAILABLE / RATE_LIMITED`。
- 明确不在响应/日志中出现：密钥、JWT、家长 token、完整 system prompt、其他班级数据、堆栈。
- 生成接口限流：默认每教师 30 秒 1 次（配置项，测试可调小）。
- 管理端资源库写接口限流：默认每管理员 60 次/60 秒（`ADMIN_RESOURCE_RATE_LIMIT_REQUESTS` / `ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS`），经 `gateway.deps.admin_write_rate_limit`，超限 429 `RATE_LIMITED`。
- 所有写操作写 `audit_logs`；只读接口（含资源导出）不写审计；资源库审计只记类别/版本/状态或导入数量，不记正文。

## 10. 前端架构

### 10.1 路由

| 路由 | 页面 | 用户 |
|---|---|---|
| `/login` | 登录 | 教师/管理员 |
| `/teacher/activities` | 活动列表 + 生成入口 | 教师 |
| `/teacher/activities/:id` | 活动详情/编辑/审核/确认/家长任务 | 教师 |
| `/teacher/classes/:id` | 班级汇总（匿名） | 教师 |
| `/p/:token` | 家长任务查看 + 反馈 | 家长（无需登录） |
| `/admin` | 只读运营页（入口 + 原有区块） | 管理员 |
| `/admin/resources` | 管理端资源库 CRUD（搜索/筛选/版本/审核/归档/导入导出） | 管理员 |

### 10.2 状态与 API 封装

- `src/api/` 统一 fetch 封装：附加 JWT、解析统一错误、带 request_id。
- 教师端用 Ant Design Form/Table/Drawer/Modal；家长端移动响应式；管理端只读运营卡片 + 资源库表格/筛选/Modal 表单/导入导出。
- 生成时显示 loading/阶段文案；失败展示统一错误信息；SAFETY_BLOCKED 展示命中规则列表。
- 不在前端做权限判断作为唯一防线；前端只控制展示。
- 所有渲染默认转义，不使用 `dangerouslySetInnerHTML`。

## 11. 测试与评测

### 11.1 测试分层

```text
tests/
  test_safety_rules.py      # SR-01~12, SR-W01~06, 年龄门
  test_activity_schema.py   # Pydantic schema/来源校验
  test_generation.py        # mock provider + 修复重试 + 失败不落库
  test_auth_permissions.py  # 登录、角色、跨班、admin 只读
  test_parent_tokens.py     # token 过期/撤销/404、匿名响应、反馈 upsert
  test_workflow.py          # draft→approve→archive、不可变、审计
  test_content_matrix.py    # 主题×年龄覆盖，至少 4 个 P0 模板/年龄
  test_admin_resources.py   # 资源库 CRUD/权限/org 隔离/版本状态/导入导出/审计/网关写限流/只读边界
  test_agent_tools.py       # ToolRegistry 白名单、5 工具契约、固定流程 tool_calls 摘要
  test_content_evaluation.py# rubric 加载/模板/严格合并/阈值汇总/CLI
```

- 与 [P0-Acceptance-Cases-v0.1.md](P0-Acceptance-Cases-v0.1.md) 的 SEC/INJ/ACL/FUNC 逐条对应。
- `evals/runner.py` 可跑快跑层（不调用真实 LLM）；慢跑层调用 DeepSeek V4 Pro 并输出 JSON 报告，默认不纳入 CI；报告记录完整候选内容、`rubric_version` 与 `human_score_summary`。
- 内容质量评分使用 `backend/evals/rubrics/teacher_content_rubric_v1.yaml`（5 个维度 1–5 分，单维度 ≥3 且用例平均 ≥3.5 通过）；`python -m evals.rubric template/merge` 生成评分表并严格校验合并，流程见 `backend/evals/scores/README.md`；`status=completed` 或 `safety_review=passed` 不等于内容评分通过。
- 测试不依赖网络；DeepSeek provider 用 mock/录制 fixture；真实 API 结果只作为演示/人工评审。

### 11.2 发布门槛

- 所有安全硬阻断、权限/token、正向流程用例通过；
- `pytest` 全绿；
- 人工检查：家长响应匿名、教师确认门、管理端只读运营与资源库权限/只读边界、日志无敏感信息。

## 12. 部署与本地运行

### 12.1 环境变量（`.env.example`）

```env
APP_ENV=development
DATABASE_URL=sqlite:///./little_sprout.db
JWT_SECRET=change-me
JWT_EXPIRE_MINUTES=720
LLM_PROVIDER=mock            # mock | deepseek
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=
LLM_MODEL=                   # API model id（如 deepseek-v4-pro；不要填显示名）
LLM_TIMEOUT_SECONDS=120
LLM_MAX_OUTPUT_TOKENS=8192
PARENT_TASK_TTL_DAYS=7
GENERATION_RATE_LIMIT_SECONDS=30
PARENT_RATE_LIMIT_REQUESTS=60
PARENT_RATE_LIMIT_WINDOW_SECONDS=60
ADMIN_RESOURCE_RATE_LIMIT_REQUESTS=60
ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS=60
```

- 启动时拒绝空/默认 `JWT_SECRET` 或缺少必要密钥的 deepseek 配置。
- `.env` 不提交；只保留 `.env.example`。

### 12.2 本地开发命令（计划）

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.seed          # 创建演示账号/班级
uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev                 # 代理 /api 到 8000
```

### 12.3 单容器

- 多阶段 Dockerfile：`node` 构建前端 → 复制 `frontend/dist` 到后端静态目录 → Python 运行 FastAPI。
- SQLite 文件挂载 volume；健康检查 `/api/health`。
- 不使用 Redis/PostgreSQL/Chroma；P0 为单实例 demo 部署。

## 13. 日志、审计与健康

- 结构化日志字段：`ts`、`request_id`、`level`、`method`、`path`、`user_id`、`role`、`status`、`latency_ms`、`error_code`。
- 禁止记录：密码、JWT、家长 token、API key、完整 prompt/模型原始响应（如需调试只记录脱敏摘要）。
- `audit_logs`：登录、生成、保存、编辑、确认、归档、家长任务创建/撤销、家长反馈、安全阻断、资源库创建/编辑/审核/归档/导入。
- `GET /api/health`：数据库可读、provider 配置状态（不返回值）、模式（mock/deepseek）、规则/内容版本。
- 异常不返回堆栈；统一 `request_id` 便于排查。

## 14. 风险与取舍

1. **DeepSeek V4 Pro 真实模型能力**：已本地验证 API model id `deepseek-v4-pro`、JSON 输出、单次生成与 18 步演示；该模型返回 reasoning tokens，需默认 8192 输出预算与 120s 超时；provider adapter 隔离，未做长期稳定性/并发压测。
2. **没有教研顾问**：内容与规则标注“待复核”；P0 不用真实儿童数据，不宣称试点成果。
3. **同步生成延迟**：目标 P95 取决于 provider；超时明确错误；P1 再考虑 SSE 进度（不流式展示未审核正文）。
4. **不引入向量库**：P0 模板量小，确定性标签检索足够；后续内容量大再评估 FTS/embedding。
5. **不照搬 ChemAI 复杂度**：不做多 Agent、MCP、OCR、考试、儿童画像；保留可测试的安全/审核/评测骨架。

## 15. 下一步实施顺序

1. **M0.5 技术探针**：验证 Python 3.13 依赖 + DeepSeek V4 Pro 调用/JSON/超时；确认 model id。
2. **M1 数据库 + 安全引擎 + pytest**：先把 SEC-01~20 与规则版本跑绿，不接 LLM。
3. **M2 mock 生成 + 活动 API**：固定流程、保存重审、状态机、限流。
4. **M3 DeepSeek 接入 + 家长匿名任务/反馈**：token、匿名响应、反馈 upsert。
5. **M4 前端教师端/家长页/管理只读页 + Docker + 演示脚本/README**。
