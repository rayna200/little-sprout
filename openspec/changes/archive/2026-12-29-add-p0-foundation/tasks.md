# Tasks

## 1. 环境探针与后端骨架

- [x] 1.1 在临时虚拟环境验证 Python 3.13 可安装 FastAPI、Pydantic v2、SQLAlchemy 2、PyYAML、LangGraph、PyJWT、bcrypt、pytest、httpx；若存在不兼容则按 Architecture 改用 Python 3.11，并记录最终 Python 版本与锁定后的依赖版本（验证：完成依赖安装与导入检查，`backend/requirements.txt` 包含可复现的锁定版本）
- [x] 1.2 创建 `backend/app/` 目录骨架（`core/`、`models/`、`schemas/`、`api/`、`services/`、`agent/`）、`backend/.env.example`、`backend/tests/` 与配置加载/校验；验证：配置单测覆盖默认/空 `JWT_SECRET` 拒绝启动与 `mock` 模式合法启动
- [x] 1.3 实现统一错误结构、`request_id` 中间件、请求体大小限制、结构化日志脱敏与 `GET /api/health`；验证：接口测试断言错误响应含 `request_id`、健康检查不回显密钥，日志捕获中不含密码/JWT/API key/完整 prompt
- [x] 1.4 实现 SQLAlchemy 2 的 9 张 P0 表模型、SQLite WAL 连接/会话与审计日志写入辅助函数；验证：数据库测试断言表集合恰为 9 张、无 `children` 表、唯一约束与 PRD v0.2 第 5 节一致，只读请求不写审计
- [x] 1.5 实现 `python -m app.seed` 与 `--reset` 演示数据脚本；验证：测试断言 seed 幂等、reset 仅重建演示 data、演示班级使用通用标签且带 `age_band`、无幼儿记录

## 2. 内容数据、加载与确定性检索

- [x] 2.1 编写 `content/safety_rules.yaml`（含 `engine_version: safety-rules-v0.1`、Hard Block SR-01~12、Warning SR-W01~06、年龄门限制、内容红线与材料风险配置）；验证：加载器成功解析并断言规则数量、ID 集合与年龄门阈值符合 Safety-Rules v0.1
- [x] 2.2 编写 `content/templates/activity_templates.yaml` 的 12 个 P0 模板（每年龄档 4 个，覆盖 `docs/Content-Model-v0.1.md` 矩阵）与 3–5 个 `content/guidelines/*.md` 短摘录（带 YAML frontmatter 来源元数据，均为 `draft`）；验证：内容矩阵测试断言每年龄档 4 个模板、所有 `source_ids`/`safety_rule_refs` 可解析、无全文复制与儿童信息
- [x] 2.3 实现根目录 `content/` 只读加载、内容 Pydantic schema 校验、主题 × 年龄矩阵与确定性检索；验证：测试覆盖缺文件/非法 YAML fail-fast、同输入检索结果一致、3–4 岁“光与透明”判定不支持、来源 ID 稳定

## 3. 安全审核引擎

- [x] 3.1 实现候选活动 Schema 校验与来源子集校验纯函数（字段边界、枚举、`requires_adult=true`、`sources ⊆ 检索结果`）；验证：单测覆盖 SEC-16、INJ-05 及各字段越界拒绝场景
- [x] 3.2 实现 Hard Block 纯函数（SR-01~12）、Age Gate 与内容红线检查；验证：单元测试逐条覆盖 SEC-01~20 并通过，且同输入两次审核结果一致
- [x] 3.3 实现 Warning 规则（SR-W01~06）、审核结果结构（`status/warnings/blocked_rules/engine_version`）与规则版本读取；验证：单测覆盖 FUNC-02~06 及“4–5 岁成人封存种子仅警告不阻断”场景
- [x] 3.4 编写不可覆盖与版本化测试（任何请求参数/角色都无法把 `blocked` 变为可保存；`engine_version` 来自规则文件）；验证：相关单测通过，被阻断候选无保存/确认路径

## 4. 认证、角色与班级权限

- [x] 4.1 实现密码 bcrypt 哈希、JWT 签发/校验、`POST /api/auth/login`、`GET /api/auth/me`、禁用账号拒绝与连续失败登录限流；验证：接口测试覆盖正确/错误登录、过期/篡改 token 401 `AUTH_REQUIRED`、第 6 次错误密码 429 `RATE_LIMITED`（ACL-11）
- [x] 4.2 实现 `GET /api/classes` 与角色/班级归属依赖，管理员写接口统一 403 `FORBIDDEN`；验证：接口测试覆盖教师仅见本人班级、跨班 403 `FORBIDDEN`（ACL-02）、未登录 401（ACL-01）、管理员写接口 403（ACL-10）、角色仅 `teacher`/`admin`

## 5. 固定生成流程与 Mock Provider

- [x] 5.1 实现 LangGraph 固定流程节点（`normalize_input → retrieve_grounding → generate_candidates → validate_schema → safety_review → build_response`）、provider 接口与 `mock` provider，`notes` 作为不可信数据输入；验证：测试断言 mock 生成 3 个有差异候选、`age_band` 来自班级、`requires_adult=true`、附安全审核结果，跨班生成 403，3–4 岁“光与透明”400 `THEME_AGE_NOT_SUPPORTED`（FUNC-07）
- [x] 5.2 实现生成 Schema 校验、最多 1 次修复重试、`repair_count` 与生成元数据记录、每教师 30 秒限流及错误映射（`LLM_TIMEOUT`/`LLM_UNAVAILABLE`/`SCHEMA_VALIDATION_FAILED`）；验证：测试覆盖 FUNC-08 429、FUNC-09 修复成功与连续失败、生成不落库、错误响应不含系统提示/密钥（INJ-01/08/10）
- [x] 5.3 验证生成流程日志与审计脱敏（攻击输入 `notes` 仍被规则阻断，日志不含 prompt/key/token）；验证：针对性测试断言生成审计/日志字段与脱敏约束

## 6. 活动保存、版本与状态机 API

- [x] 6.1 实现 `POST /api/activities` 保存草稿：服务端重新执行矩阵/检索/Schema/来源/安全审核，忽略客户端伪造 `safety_review`/`sources`，通过时原子创建活动+版本 1+审核记录，阻断返回 422 `SAFETY_BLOCKED` 且不落库；验证：接口测试覆盖成功 201、伪造审核/来源被忽略、阻断无新增记录
- [x] 6.2 实现 `GET /api/activities` 过滤/分页与 `GET /api/activities/:id` 详情（含当前版本、最新审核、任务数），落实教师本班与管理员只读权限；验证：接口测试覆盖列表隔离、详情字段、不存在 404 `ACTIVITY_NOT_FOUND`
- [x] 6.3 实现 `PATCH /api/activities/:id` 草稿编辑：仅内容顶层字段可改、受保护字段不可改，重审通过创建 `version_no+1` 并把新审核 `warnings_acknowledged` 置 `false`，阻断返回 422 且不产生新版本；验证：测试覆盖新版本生成、阻断保持旧版本、受保护字段尝试修改被拒绝/忽略
- [x] 6.4 实现 `POST /api/activities/:id/approve` 与 `POST /api/activities/:id/archive`：最新审核须 `passed`，warnings 未显式确认返回 409 `WARNINGS_NOT_ACKNOWLEDGED`，确认成功写 `approved`/确认人/时间；`approved` PATCH 返回 409 `ACTIVITY_IMMUTABLE`；归档覆盖 draft/approved；验证：接口测试覆盖 FUNC-01、ACL-04 及归档状态约束
- [x] 6.5 验证活动写操作审计与匿名边界：保存、编辑、确认、归档、安全阻断均写审计日志且不含密钥/token/完整 prompt，响应与数据模型无幼儿/诊断/排名字段；验证：审计集成测试通过

## 7. 集成验收与交付文档

- [x] 7.1 运行完整 `backend` pytest 快跑套件并核对验收映射：SEC-01~20、FUNC-01~09、ACL-01~05/10/11 及适用的 INJ 用例全部通过，结果与断言 ID 可追溯；验证：`pytest` 全绿且测试报告/用例名体现验收 ID
- [x] 7.2 补充本地运行说明（依赖安装、`copy .env.example .env`、`python -m app.seed`、`uvicorn app.main:app --reload --port 8000`、演示账号说明与“演示内容待教研复核”声明）；验证：按文档命令可本地启动并访问 `/api/health` 与 mock 生成接口
- [x] 7.3 记录本变更未覆盖的验收项归属（ACL-06~09/12、FUNC-10 归 `add-p0-parent-tasks`；真实 DeepSeek 探针与调用归 `add-deepseek-provider`；页面与部署归后续前端/部署变更）；验证：变更说明或测试文档中明确列出未覆盖项与归属

## Workflow follow-up

- 实现与评审完成后，运行 OpenSpec archive 流程归档本变更，并把 delta specs 同步到 `openspec/specs/`。
- 归档后确认未覆盖的家长任务、真实 provider、前端与部署变更已作为后续计划记录。
