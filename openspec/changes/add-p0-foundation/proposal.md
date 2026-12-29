# Proposal

## Why

LittleSprout 的产品、架构、安全规则与验收基线已在 `docs/` 中定稿，但仓库尚无任何可运行代码、数据库或测试；`content/` 也只有 README 占位。需要先落地 P0 的基础底座：可运行的 FastAPI + SQLite 后端、确定性安全规则引擎、内容只读加载、mock 生成流程与活动生命周期 API，并用验收用例建立自动化测试基线，后续的家长任务、真实 DeepSeek provider、前端与部署才有可靠地基。

## What Changes

- 新建 `backend/` 工程骨架（FastAPI + Pydantic v2 + SQLAlchemy 2 + SQLite WAL），包含配置、统一错误/request_id、结构化日志脱敏、审计日志、健康检查与演示 seed/reset 脚本。
- 建立 P0 的 9 张表与约束（`organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`）；**不建 `children` 表**，不采集幼儿个人信息。
- 实现教师/管理员认证与权限：用户名密码登录、JWT、`/auth/me`、`/classes`，服务端校验班级归属与角色权限，登录失败限流，启动拒绝空/默认 `JWT_SECRET`。
- 补齐根目录 `content/` 的最小只读内容数据并实现加载/检索：`content/safety_rules.yaml`、12 个 P0 活动模板、3–5 条公开指南短摘录（带来源元数据，状态标记 `draft` / 待教研复核）、主题 × 年龄矩阵与确定性来源检索。
- 实现带版本号的确定性安全审核引擎：Schema 校验、Hard Block（SR-01~12）、Age Gate、Warning（SR-W01~06）、内容红线、`sources` 来源校验；输出 `passed/blocked`、命中的规则与 `engine_version`，Hard Block 不可覆盖。
- 实现固定生成流程（LangGraph 状态编排）与 mock provider：`POST /api/activities/generate` 返回 3 个有差异的候选及安全审核结果，不落库；执行主题-年龄校验、Schema 校验与最多 1 次修复重试、生成限流，并把 `notes` 当作不可信数据。
- 实现活动保存与生命周期 API：保存选中候选为 `draft` 时服务端重新检索/校验/审核；草稿编辑生成新版本并重审；`approve` 需最新审核 `passed` 且显式确认 warnings；`approved` 不可修改；支持归档、列表与详情；写操作记录审计日志。
- 建立 pytest 快跑测试基线，逐条对应 `docs/P0-Acceptance-Cases-v0.1.md` 中本变更覆盖范围的 SEC/INJ/ACL/FUNC 用例。

**不在本变更范围：** 家长任务/反馈/班级汇总 API、管理端只读 API 与页面、真实 DeepSeek provider 调用、前端页面、Docker 镜像、慢跑层评测报告与人工评审、内容教研复核。

## Capabilities

### New Capabilities

- `platform-core`: 应用运行底座——配置与环境校验、9 张表持久化与 SQLite WAL、统一错误格式与 `request_id`、日志脱敏、审计日志、健康检查、演示数据 seed/reset。
- `identity-access`: 教师/管理员登录与 JWT 会话、角色与班级归属校验、登录限流、管理员只读边界。
- `content-grounding`: 根目录 `content/` 只读内容模型、主题 × 年龄矩阵、模板/指南来源 ID 与确定性检索。
- `safety-review`: 版本化的确定性安全审核引擎，覆盖 Schema、Hard Block、Age Gate、Warning、内容红线与来源校验。
- `activity-generation`: 教师侧 mock 生成——固定流程编排、3 个候选、Schema 修复重试、主题-年龄校验、限流、生成元数据、生成不落库。
- `activity-lifecycle`: 活动保存、版本、审核绑定、确认/归档状态机、不可变性、列表/详情与审计。

### Modified Capabilities

（无：项目尚无已归档的主规格。）

## Impact

- 新增代码：`backend/app/`（`core/`、`models/`、`schemas/`、`api/`、`services/`、`agent/`、`seed.py`）、`backend/tests/`、`backend/requirements.txt`、`backend/.env.example`。
- 新增内容数据：`content/safety_rules.yaml`、`content/templates/activity_templates.yaml`、`content/guidelines/*.md`（均为演示草稿，待教研复核）。
- 新增 API：`/api/health`、`/api/auth/login`、`/api/auth/me`、`/api/classes`、`/api/activities/generate`、`/api/activities`、`/api/activities/:id`、`/api/activities/:id/approve`、`/api/activities/:id/archive`。
- 依赖：FastAPI、Pydantic v2、SQLAlchemy 2、LangGraph、PyJWT、bcrypt/argon2、pytest、httpx；不引入 Redis、PostgreSQL、Chroma、torch。
- 需先完成 Python 3.13 依赖兼容性探针；不锁定真实的 DeepSeek model id（本变更只用 mock provider）。
- 参考依据：`docs/PRD-v0.2.md`（含第 14 节逻辑一致性约束）、`docs/Architecture-v0.1.md`、`docs/Safety-Rules-v0.1.md`、`docs/Ethics-Threat-Model-v0.1.md`、`docs/P0-Acceptance-Cases-v0.1.md`、`docs/Content-Model-v0.1.md` 与 ADR-0001~0004。
