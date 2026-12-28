# LittleSprout / 芽芽科学 — 会话交接文档

> 日期：2026-12-28  
> 当前阶段：**产品/架构/内容/治理文档与仓库初始化已完成（本地 git 仓库，无 remote），尚未开始业务代码、尚未安装项目依赖。**  
> 项目根：`F:\little-sprout`  
> 新会话入口建议：先完整读取本文件，再读取 `AGENTS.md` 与 `docs/PRD-v0.2.md`。

## 1. 项目一句话

**芽芽科学 / LittleSprout**：面向 3–6 岁幼儿园教师的科学探究活动生成、安全审核与家园共育助手；定位为个人简历项目 / 可演示 MVP。

核心闭环：

```text
教师选班级（班级自带年龄段）/主题/材料/时长
  → AI 生成 3 个候选活动
  → Pydantic schema + 确定性安全规则审核
  → 教师修改并确认（draft → approved）
  → 生成匿名家长任务链接
  → 家长查看家庭延伸任务、提交完成状态和简单反馈
  → 教师查看本班匿名汇总
```

**不做**：幼儿独立账号/自由 AI 聊天/AI 陪伴；考试、分数、排名、错题本、BKT/CAT/FSRS、小学化；儿童发展诊断/能力标签/长期画像；化学内容；完整幼儿园 ERP。

## 2. 用户已确认的决定（新会话不要重复问）

1. **目标**：为了简历项目，不追求生产级多租户 SaaS。
2. **实现路线**：另起一个小项目，只借鉴 ChemAI 的方法、架构、规范和少量通用模式，**不改造/不启动 ChemAI 代码**。
3. **方向**：家园共育 / 教师工作流。
4. **LLM**：DeepSeek V4 Pro，通过 OpenAI-compatible 接口；实际 API model id 放在 `LLM_MODEL`，**尚未验证真实 model id / JSON 能力 / 成本**；测试使用 mock provider。
5. **前端**：React 18 + Vite + TypeScript + Ant Design 5 + React Router；同一 SPA 中做教师端、家长移动响应式页 `/p/:token`、管理端只读页；不引入 Next.js/SSR/Tailwind 硬依赖。
6. **P0 管理端**：只做最小只读运营页（计数、最近安全阻断、最近审计、规则/来源/评测报告入口）；不做账号/班级/内容 CRUD；演示账号与班级由 seed 脚本创建。
7. **全匿名**：P0 不建 `children` 表，不采集幼儿姓名/人脸/声纹/生日/住址/健康信息；家长端不返回幼儿/班级/教师/组织身份信息；内部班级用通用标签（如“中班A”）。教师/管理员内部登录账号不属于幼儿数据。
8. **工作方式**：目前仍在讨论/设计阶段；**不要未经确认直接开始写业务代码、解压/安装 ChemAI、修改 ChemAI**。
9. **内容位置**：所有幼儿领域内容统一放在 `F:\little-sprout\content\`，不放 Alice/ChemAI 目录。

## 3. 当前文件清单（全部在 `F:\little-sprout`）

### 根目录

| 文件 | 用途 |
|---|---|
| `README.md` | 项目入口、文档索引、当前边界 |
| `AGENTS.md` | agent 工作约定、必读文档、不可违反红线、OpenSpec/issue tracker 约定 |
| `GLOSSARY.md` | 领域术语唯一命名源 |
| `HANDOFF.md` | 本交接文档 |
| `.gitignore` | env/db/node_modules/venv/graphify 缓存等忽略规则 |
| `.scratch/.gitkeep` | 本地 issue tracker 占位 |
| `.zcode/config.json` | workspace 级 gbrain MCP（stdio） |
| `graphify-out/` | 知识图谱产物（`GRAPH_REPORT.md` / `graph.html` / `graph.json`；cache 忽略） |

### 核心设计文档（`docs/`）

| 文件 | 内容 |
|---|---|
| `PRD-v0.2.md` | **当前有效 PRD（决策收敛版）**：定位、角色、主流程、状态机、M1–M8 功能、数据模型、API、Agent 流程、安全、评测、里程碑、已确认决策、逻辑一致性约束（第 14 节）、伦理关联（第 15 节） |
| `PRD-v0.1.md` | 初稿，保留作历史，不作为当前依据 |
| `Architecture-v0.1.md` | 技术架构：目录结构、技术选型、网关、LangGraph 固定流程、provider、规则引擎、数据/API 约定、前端、测试、部署、日志审计 |
| `Content-Model-v0.1.md` | 主题 × 年龄矩阵、P0 12 个核心模板、模板 YAML schema、指南摘录模型、内容建设顺序 |
| `Safety-Rules-v0.1.md` | SR-01~12 Hard Block、SR-W01~06 Warning、年龄门、材料/内容红线、AI 审核流程、评测方向 |
| `Ethics-Threat-Model-v0.1.md` | 伦理原则、伦理风险 E-01~12、威胁模型 T-01~17、P0 工程要求、事故处理、未解决项 |
| `P0-Acceptance-Cases-v0.1.md` | P0 安全验收用例：20 条硬阻断、10 条 Prompt 注入、12 条权限/token、10 条正向/告警/一致性、人工评审 + 发布门槛 |
| `Activity-Themes-v0.1.md` | 10 个示例主题（候选内容库，含部分 P1 主题） |

### ADR（`docs/adr/`）

- `0001-fastapi-sqlite-fixed-workflow.md`：FastAPI + SQLite + LangGraph 固定小流程；不做多 Agent/MCP/自由 ReAct/Redis/Postgres/Chroma/torch
- `0002-adult-mediated-ai-and-anonymous-data.md`：成人中介 AI、无儿童账号/无儿童表、家长匿名 token、反馈唯一最新、管理端只读
- `0003-deterministic-safety-gate.md`：Hard Block 确定性规则先于 LLM 结果落库/确认；服务端保存时重新校验；approved 不可变；warning 确认
- `0004-content-root-folder.md`：幼儿内容统一根目录 `content/`；内容/文档/代码分离

### 项目治理（`docs/agents/`、`openspec/`）

- `docs/agents/domain.md`
- `docs/agents/issue-tracker.md`（本地 Markdown `.scratch/` 约定）
- `docs/agents/triage-labels.md`
- `openspec/config.yaml`（OpenSpec 2.1.0 初始化：`schema: spec-driven`、语言 zh）
- `openspec/specs/`、`openspec/changes/archive/`（空）
- `.agents/skills/`：6 个通用 OpenSpec 技能（`openspec-*`）；`.zcode/skills/` 同步一份副本
  - 注意：`openspec init` 自动从 GitHub 拉取 ZCode 技能失败（本机代理），当前技能是从本机 ChemAI 的通用 OpenSpec 技能复制来的；不是化学业务代码。
- **尚未创建任何 OpenSpec spec/change**；`openspec list --specs` 为空。

### 幼儿内容目录（`content/`）

```text
content/
├─ README.md                  # 内容边界、来源/版权/匿名要求
├─ guidelines/README.md       # 公开指南摘录占位，尚未填内容
└─ templates/README.md        # 活动模板占位；尚未创建 activity_templates.yaml
```

**尚未完成的内容文件：**

- `content/templates/activity_templates.yaml`（P0 需要 12 个模板）
- `content/guidelines/*.md`（公开指南短摘录 + 来源元数据）
- `content/safety_rules.yaml`（实现时从安全规则文档转换）

### 状态

- **无 `backend/`、无 `frontend/`、无业务代码、无依赖安装、无 `.env`**；已 `git init` 并完成初始提交（local-only，无 remote）。
- 已生成 `graphify-out/` 知识图谱；已注册并同步 gbrain source `little-sprout`（18 pages）。
- 当前没有运行中的 LittleSprout 服务。
- Alice 项目（`F:\football agent`）已有独立管理后台实现，和 LittleSprout 无关；不要混淆/改动。
- ChemAI 只做了只读盘点，未解压、未安装、未启动、未修改。

## 4. 关键设计细节（新会话必须知道）

### 4.1 P0 范围

- 教师/管理员登录、班级（带 `age_band`）、演示 seed。
- 教师按班级年龄段/主题/材料生成 3 个候选活动（同步请求，P0 不做 SSE）。
- 确定性安全审核（Schema → 来源校验 → Hard Block/Age Gate/Warning → 教师确认）。
- 活动版本与状态：`draft → approved → archived`；只有 draft 可编辑，编辑生成新版本并重审；approved 不可变。
- 家长匿名任务：32 字节随机 token，只存 SHA-256 哈希，7 天过期，可撤销，父页面无账号；无效/过期/撤销统一 404 `TASK_NOT_FOUND`。
- 班级匿名汇总：任务状态分布和反馈摘要，无幼儿/排名。
- 管理端只读页：计数、最近安全阻断、最近审计、规则/来源/评测入口。

### 4.2 逻辑不变量（PRD 第 14 节）

1. 班级 `age_band` 是唯一年龄来源，活动创建保存快照，请求不能覆盖。
2. 主题必须在配置列表且匹配当前年龄模板，否则 400 `THEME_AGE_NOT_SUPPORTED`。
3. `/activities/generate` 只返回候选、不落库；`/activities` 保存时服务端重新检索/Schema/安全审核，不信任客户端 `safety_review`/`sources`。
4. 审核绑定版本；新版本重置 `warnings_acknowledged=false`；确认需最新审核 pass。
5. `approved` 活动不可 PATCH；家长任务绑定创建时 `activity_version_id`。
6. Hard Block 不可由教师/管理员/LLM 覆盖。
7. 家长端全匿名；无效/过期/撤销 token 统一 404。
8. 每任务只保留一条最新 `parent_feedback`（UNIQUE，upsert）。
9. LLM 只生成候选，不直接保存/确认/发家长/面向幼儿。
10. 活动状态持久化；家长任务状态由 `revoked_at`/`expires_at` 派生。

### 4.3 P0 数据表（9 张，不建 children）

`organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`

字段与 API 细节见 PRD 第 5、6 节。

### 4.4 P0 主题-年龄矩阵

P0 最小模板集 **12 个（每个年龄档 4 个）**：

- 3–4 岁：沉与浮（初）、影子（初）、声音（主）、颜色（主）
- 4–5 岁：沉与浮（主）、影子（主）、磁铁（主）、种子（主）
- 5–6 岁：磁铁（进）、种子（进）、纸张（主）、光与透明（主）

P1 扩展：风、冰、其他变体/主题。`Activity-Themes-v0.1.md` 是 10 个主题候选库，其中部分主题属于 P1；实际 P0 只开放上表 12 个模板对应的主题+年龄组合。

### 4.5 技术架构

- 后端：Python 3.11–3.13、FastAPI、Pydantic v2、SQLAlchemy 2、SQLite WAL、LangGraph 固定流程、PyJWT、bcrypt/argon2、pytest。
- Provider：`LLM_PROVIDER=mock | deepseek`；DeepSeek V4 Pro 通过 OpenAI-compatible；`LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` 放环境变量；不写死真实 model id；无四级容灾；不记录 prompt/密钥。
- 生成流程：`normalize → retrieve → generate → validate → safety_review → response`；最多修复重试 1 次；失败不保存。
- 检索：`content/` 文件确定性标签/关键词匹配；P0 不用 embedding/Chroma/torch。
- 网关：借鉴 ChemAI 的统一鉴权/错误格式/request_id/限流/审计；**不做** 50+ 端点、SSE 逐 Token 输出、MCP 外部工具、意图分类、自由 ReAct、内联前端路由桥接。
- 前端：React 18 + Vite + TypeScript + Ant Design 5 + React Router；路由 `/teacher/...`、`/p/:token`、`/admin`；构建产物由 FastAPI 托管。
- 部署：单容器 Dockerfile；无 Redis/PostgreSQL/Chroma；部署前 local dev 命令见 Architecture-v0.1 §12。

## 5. ChemAI 参考素材（只读盘点，不是依赖）

用户电脑里有旧 ChemAI 素材，**无需启动/解压即可继续设计**：

- `F:\chemai`：仅产品文档仓库（DESIGN.md、SWOT、价值主张、用户素材、openspec 空结构）；git remote `https://github.com/rayna200/chemai`
- `E:\BaiduNetdiskDownload\L3文件\chemai源码`：**解压不完整**（624 文件；缺 frontend/data/chromadb/tests/evals/scripts）
- `E:\BaiduNetdiskDownload\L3文件\chemai源码.zip`：完整源码包（约 130MB；含前端、数据、测试等），需要时再用
- `F:\football-agent-worktrees\资料库\...\chemai源码.zip`：完整源码另一副本
- `E:\BaiduNetdiskDownload\L3文件\PRD-智辅化学-Agent产品需求文档.md`：1701 行 ChemAI PRD（可参考结构/评测/护栏方法，不能照搬化学内容和指标）
- `E:\BaiduNetdiskDownload\L3文件\AI化学教学Agent项目-简历-单人版.md`：简历写法参考
- WorkBuddy 会话 `C:\Users\hp\.workbuddy\projects\f-chemai-docs\44d54449-17b3-4626-9b62-2c13e359afa3.jsonl`：SWOT/价值主张分析记录
- 本机无完整 ChemAI 运行环境（Python 3.13 无 fastapi/langgraph 等；WorkBuddy 的 `learning-assistant` 环境有 chromadb/sentence-transformers/torch，但不是完整 ChemAI 环境）

参考原则：只借 ChemAI 的**平台架构、网关规范、安全规则确定性、角色/工具白名单、双轨评测、PRD/ADR 方法**；不搬化学题库/化学安全规则/OCR/考试/BKT/CAT/FSRS/学生自由 AI 助教/业务数字。

## 6. 还没做的事 / 下一步顺序

### 明确尚未完成

- 没有创建 OpenSpec change/spec（仅初始化 config 和技能）
- git 已 init/commit（local-only）；尚未配置 GitHub remote
- 没有创建 backend/frontend 代码或依赖环境
- 没有实际编写 12 个活动模板、指南摘录、`safety_rules.yaml`
- 没有验证 DeepSeek V4 Pro API/model id/JSON/超时/预算
- 没有做 M1 测试或任何运行验证

### 推荐下一步（按顺序）

1. **先创建第一个 OpenSpec change**（如 `add-p0-foundation`），聚焦：项目骨架、数据库、安全规则引擎、mock provider、核心 API。可以先在 `.scratch/` 建对应 spec/issues，但 OpenSpec 是正式变更记录。
2. **M0.5 技术探针**：在本机验证 Python 3.13 依赖（FastAPI/SQLAlchemy/LangGraph/OpenAI-compatible SDK）与 DeepSeek V4 Pro：
   - 确认真实 `base_url`、模型 id、是否有 JSON/structured output、超时和成本；
   - 若 Python 3.13 有依赖不兼容，改用 Python 3.11 虚拟环境。
3. **M1 后端骨架**：先做数据库 + 安全规则引擎 + pytest，优先让 `P0-Acceptance-Cases-v0.1.md` 的 SEC/ACL 用例通过；不接 LLM。
4. **M2 mock 生成 + 活动 API**：固定流程、保存重审、状态机、限流；**M3 再接 DeepSeek**。
5. **M4 家长匿名任务 + 反馈 + 班级汇总**；**M5 前端教师端/家长页/管理只读页 + Docker/README/评测报告**。
6. 内容工作可与 M1 并行：完成 `content/templates/activity_templates.yaml` 12 个模板、指南摘录（来源元数据）和 `content/safety_rules.yaml`。

## 7. 实施前待确认/核对

- DeepSeek V4 Pro 的真实 API model id / API 地址 / 响应格式 / 预算；`LLM_MODEL` 不能靠猜写死。
- Python 版本选择（3.13 兼容性探针优先；否则安装 3.11）。
- 模型调用栈二选一：LangGraph + OpenAI-compatible SDK，或 LangGraph + langchain-openai；不要同时引入两套调用栈。
- 12 个模板和指南摘录需要人工审校；没有幼教教研/保健顾问，所有内容标 `draft/待教研复核`，不能宣称真实园所验证。
- 如未来接入真实园所，需重新做儿童隐私影响评估、监护人同意、内容审核和删除机制；P0 不采集真实儿童数据。
- OpenSpec ZCode 技能当前是本地复制；后续 `openspec update` 可能需代理，不要因此阻塞项目文档工作。

## 8. 红线（新会话务必遵守）

- 不要未经用户明确确认就安装依赖、解压/运行 ChemAI、修改 Alice、开始写业务代码。
- 不要新建 `children` 表或采集幼儿个人信息；家长端全匿名。
- 不要给幼儿开放 AI 聊天/陪伴；不要做诊断、排名、考试、小学化。
- 不要让 LLM 直接保存/确认/发布活动；必须 Schema + 来源校验 + 确定性安全规则 + 教师确认。
- Hard Block 不可被任何角色或模型覆盖。
- 不复制教材/绘本全文；指南只做必要短摘录并标来源。
- 不把 ChemAI 的化学内容/业务指标/“已试点”等表述搬到 LittleSprout。
- 不把 `.env`、API key、家长 token、完整 prompt 写进文档/日志/仓库。
- 所有幼儿领域内容放 `F:\little-sprout\content\`，文档放 `docs/`，不混入 Alice/ChemAI。

## 9. 新会话建议开场

可以直接对新会话说：

> 请先完整读取 `F:\little-sprout\HANDOFF.md`、`AGENTS.md` 和 `docs/PRD-v0.2.md`，我们继续做 LittleSprout。当前阶段仍按交接文档，先不要直接写代码，先确认下一步（OpenSpec change / 技术探针 / 12 个模板）。  
> （如果你已经决定进入实施，再补充“现在开始创建 OpenSpec change add-p0-foundation”或“现在开始 M0.5 技术探针”。）
