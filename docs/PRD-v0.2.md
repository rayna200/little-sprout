# 芽芽科学 / LittleSprout — 产品需求文档 v0.2（决策收敛版）

> 状态：ACTIVE（产品定义与实现范围；P0 已实现并同步）  
> 日期：2026-12-28（2026-12-29 同步管理端资源库边界与演示验证状态，见 ADR-0005）  
> 定位：个人简历项目 / 可演示 MVP  
> 已确认决策：DeepSeek V4 Pro（OpenAI-compatible）+ React 18/Vite/TS/Ant Design 5 + P0 管理端只读运营页与受控资源库 + 全匿名  
> 关联文档：[技术架构 v0.1](Architecture-v0.1.md)｜[内容模型 v0.1](Content-Model-v0.1.md)｜[伦理与威胁模型 v0.1](Ethics-Threat-Model-v0.1.md)｜[安全规则 v0.1](Safety-Rules-v0.1.md)｜[10 个示例活动主题 v0.1](Activity-Themes-v0.1.md)｜[P0 安全验收用例 v0.1](P0-Acceptance-Cases-v0.1.md)  
> 方法参考：ChemAI 的分层架构、角色护栏、双轨评测、PRD 与 ADR 结构；**不继承化学领域内容、考试闭环和原有业务指标**。

## 0. 文档约定

- **P0**：MVP 必须实现，能完整演示和写进简历。
- **P1**：有余力再做，不阻塞 MVP。
- **不做**：明确排除，防止范围膨胀。
- 所有“目标值/验证目标”均为尚未验证的产品假设，不是已有成果。
- 本文中的“幼儿”指 3–6 岁儿童；“教师”指幼儿园带班教师；“家长”指幼儿监护人。

---

## 1. 产品定义

### 1.1 一句话定位

**面向 3–6 岁幼儿园教师的科学探究活动生成、安全审核与家园共育助手。**

### 1.2 产品要解决的问题

1. **教师备课重复度高**：准备一次科学探究活动，要查指南、找材料、判断安全性、设计观察点和家长任务。
2. **通用 AI 不可直接用于幼儿场景**：容易生成超龄、危险、小学化、带诊断标签或需要昂贵材料的内容。
3. **家园共育缺少轻量闭环**：活动结束后，家长往往只收到照片/通知，缺少可执行的亲子延伸任务和简单反馈。
4. **现有竞品各自偏科**：家园共育平台偏沟通/管理，科学启蒙产品偏家庭订阅/实物盒子；教师“安全活动设计 + 家庭延伸”的工作流不深。

### 1.3 产品不做什么

- 不做完整幼儿园 ERP：考勤、视频监控、缴费、园务、家长社区。
- 不做幼儿独立账号、幼儿自由聊天、AI 陪伴、语音互动。
- 不做考试、分数、排名、错题本、BKT/CAT/FSRS、小学化训练。
- 不做儿童发展诊断、能力标签、长期画像。
- 不做化学实验、明火、加热、用电、危险材料。
- 不做真实园所试点承诺；没有真实教师反馈前，内容全部标注“演示/待教研复核”。

### 1.4 核心价值主张

> 教师只需选择年龄段、主题和手边材料，就能得到 3 个结构完整、经过安全规则审核的科学活动候选；确认后一键生成家长亲子任务，并看到家庭反馈。

**核心差异点：**

- **安全审核前置**：先过确定性规则，再让教师看到；
- **成人中介**：AI 只服务教师和家长，不直接面向幼儿；
- **教师工作流**：不是内容商城，是“生成—审核—确认—家庭延伸—反馈”；
- **可审计、可评测**：每个活动有版本、审核记录、来源和评测用例。

---

## 2. 用户与角色

### 2.1 用户角色

| 角色 | 核心诉求 | 使用端 | 权限摘要 |
|---|---|---|---|
| 教师 | 快速准备安全活动；确认后发给家长；看本班反馈 | Web 教师工作台 | 管理自己班级的活动、版本、家长任务 |
| 家长 | 知道今天/本周在家做什么；简单反馈 | 手机 H5（授权链接） | 只读自己任务；提交一次反馈；不可看其他家庭 |
| 管理员 | 查看内容来源、审计、评测结果；维护指南摘录/活动模板/参考资料资源库 | Web 管理端 | 只读运营数据 + 受控资源库 CRUD（独立 `resources` 表）；不可编辑安全规则/审计/已确认活动/家长反馈/账号 |
| 幼儿 | 不直接使用产品 | 无 | **无账号、无 AI 对话、无个人信息录入** |

### 2.2 关键用户故事

**教师：**

- 作为教师，我选择中班、主题“沉与浮”、可用材料“水盆、塑料积木”，希望得到 3 个安全、步骤清楚的活动方案。
- 作为教师，我希望看到每个方案命中了哪些安全规则，哪些需要成人陪同。
- 作为教师，我希望生成后可以修改活动名称、步骤和家庭任务；保存前系统重新审核。
- 作为教师，我希望确认后的活动不可被随意改动，并能生成一个家长二维码/链接。
- 作为教师，我希望看到本班多少家庭已查看、已完成、有什么简单反馈，但不看其他班、不排名。

**家长：**

- 作为家长，我打开教师发来的链接，能看到一个简单的亲子延伸任务、材料和安全提示。
- 作为家长，我可以标记“已完成/部分完成/未完成”并留一句反馈；不需要注册账号。
- 作为家长，我不希望看到其他孩子信息、排名或给孩子贴标签。

**管理员：**

- 作为管理员，我可以查看所有活动、安全阻挡记录、审计日志和评测运行结果。
- 作为管理员，我能看到活动引用了哪些公开指南/模板来源。
- 作为管理员，我可以在独立资源库中维护指南摘录、活动模板与参考资料（文本/链接），并支持搜索筛选、版本、审核、归档与导入导出；这些资源暂不接入生成检索。

---

## 3. 核心业务流程

### 3.1 主流程（唯一 P0 闭环）

```mermaid
flowchart TD
  A[教师登录] --> B[选择班级（班级自带年龄段）/主题/材料/时长]
  B --> C[生成 3 个候选活动]
  C --> D[结构校验 + 安全规则审核]
  D -->|全部阻断| E[返回阻断原因，允许调整输入重试]
  D -->|有可用候选| F[教师选择候选并保存为草稿]
  F --> G[教师编辑/微调（可选）]
  G --> H[重新安全审核]
  H -->|阻断| G
  H -->|通过| I[教师确认 approved]
  I --> J[生成家长授权链接]
  J --> K[家长查看亲子任务]
  K --> L[家长提交完成状态 + 简单反馈]
  L --> M[教师查看本班汇总]
```

### 3.2 关键状态

**活动状态：**

```text
draft ──approve──> approved ──archive──> archived
  │                  │
  └─archive──────────┴─────────────> archived
```

- `draft`：可编辑；每次编辑生成新版本并重新走安全审核。
- `approved`：当前已通过审核、供家长任务引用；**不可直接编辑**（需要修改则新建活动/生成新版本，P1 再做复制草稿）。
- `archived`：不再生成新家长任务；历史任务仍可查看/撤销。

**安全审核状态：**

- `passed`：无硬阻断；可以包含 `warnings`（需教师确认）。
- `blocked`：命中 Hard Block；不能保存为可确认活动。

**家长任务状态：**

- `active`（未过期、未撤销）→ `expired` / `revoked`
- 家长反馈：`done` / `partial` / `not_done`（可附带 ≤300 字文字反馈）。

---

## 4. 功能需求（按模块）

### M1 账号、组织与班级

**P0：**

- 邮箱/用户名 + 密码登录；密码使用 bcrypt/argon2 哈希；JWT 会话。
- 角色：`teacher`、`admin`。
- 基础实体：`organization`（园所，demo 默认 1 个）、`class`（班级，含 `age_band`）。
- 教师只能访问自己班级；管理员可读全园。
- 提供 seed 脚本创建演示账号、1 个班级和示例内容。
- **不建立幼儿账号表，不录入真实幼儿姓名。**

**验收：**

- 未登录访问业务接口返回 401；教师访问其他班级返回 403；管理员可查看全园审计。

### M2 活动生成

**输入：**

```json
{
  "class_id": "cls_demo",
  "theme": "沉与浮",
  "materials": ["透明水盆", "水", "大块塑料积木", "木块"],
  "duration_minutes": 12,
  "notes": "户外或室内均可，班里孩子人数较多"
}
```

**输出：** 3 个候选活动；每个候选包含：

```json
{
  "title": "沉与浮小实验",
  "age_band": "4-5",
  "domain": "科学",
  "duration_minutes": 12,
  "requires_adult": true,
  "materials": ["透明塑料盆", "水", "大块塑料积木", "木块"],
  "steps": ["先猜一猜哪些会浮起来", "放入水中观察", "说一说发现"],
  "safety_notes": ["成人全程陪同", "水浅、防滑、不用玻璃"],
  "observation_indicators": ["是否先预测再操作", "能否描述沉浮现象"],
  "home_extension": "和家长在洗澡时找 3 样东西猜沉浮（成人陪同）",
  "sources": ["template:floating", "guide:3-6-science-01"],
  "safety_review": {
    "status": "passed",
    "warnings": [],
    "blocked_rules": []
  }
}
```

**生成规则：**

- 只使用本地检索到的指南摘录与活动模板作为内容依据；不开放网页搜索。
- 必须返回合法 JSON；字段、长度、年龄段、时长范围受 Pydantic 模型约束。
- `age_band` 不由请求指定，始终取 `class.age_band`；活动创建时写入快照，保证与班级一致。
- `theme` 必须属于配置的主题列表，且该主题支持当前班级年龄段；否则返回 400 `THEME_AGE_NOT_SUPPORTED`（P0 不开放自由主题）。
- `sources` 必须来自本次服务端检索结果；不允许模型编造来源 ID。
- 生成接口不落库；保存活动时服务端重新执行检索、Schema 和安全审核，不信任客户端回传的 `sources` 或审核结果。
- 默认 `requires_adult = true`；任何候选不得把成人陪同标为 `false`。
- 3 个候选需有差异（至少步骤或材料组合不同），不能只换标题。
- 模型不可用或结构校验失败时：最多一次修复重试；仍失败则返回明确错误，不保存半成品。
- 生成接口需限流（默认每教师 30 秒最多 1 次，配置可调）并记录延迟/模型/prompt 版本。
- 受控工具层：固定流程通过白名单服务端工具执行模板/指南检索、年龄门规则读取、候选 Schema/来源校验与确定性安全审核；模型 MUST NOT 自主选择/构造/调用工具，工具结果不能绕过确定性安全门；`meta.tool_calls` 仅记录工具名称、状态与耗时，不记录参数原文/完整 prompt/候选正文。

**P1：** 生成历史、按主题模板微调、多语言。

### M3 安全审核引擎

**输入：** 候选活动 JSON + 年龄段 + 材料列表 + 安全规则版本。  
**输出：**

```json
{
  "status": "passed | blocked",
  "warnings": [
    { "rule_id": "SR-W01", "message": "活动包含水，需提醒地面防滑" }
  ],
  "blocked_rules": [
    { "rule_id": "SR-04", "message": "材料含小零件，不适合 3–4 岁" }
  ],
  "engine_version": "safety-rules-v0.1"
}
```

**规则分层：**

1. **Hard Block（阻断）**：`Safety-Rules-v0.1.md` 的 SR-01 ~ SR-12。
2. **Age Gate（年龄）**：步骤数、时长、材料颗粒度、是否需要等待/记录。
3. **Material Risk（材料）**：水、食物过敏原、尖锐、玻璃、强磁、带电、户外等 warning。
4. **Content Compliance（内容）**：无小学化、无诊断标签、无排名、无广告/夸大、无隐私采集。
5. **Schema（结构）**：必填字段、枚举、长度、步骤/材料数量边界。

**规则执行要求：**

- 全部规则为**纯函数/确定性代码**，不依赖 LLM；有版本号。
- 保存活动草稿前、提交教师确认前都要重新执行，防止绕过前端修改。
- Hard Block 后该候选不可被确认；教师需要修改输入或内容后重试。
- 所有审核结果写 `safety_reviews` 和审计日志。

**P0 不实现：** 规则可视化编辑器；规则文件由研发/内容维护，管理端只读展示规则版本和命中记录。

### M4 教师编辑、确认与版本

- 保存选中候选 → 创建 `activity` + `activity_version(1)` + `safety_review`；仅当审核为 `passed`。
- 教师编辑草稿内容（仅允许 content 顶层字段，不允许修改 `class_id/age_band/status/current_version_id`）→ 服务端校验并重新做安全审核：
  - 通过：生成新版本 `version_no + 1`，更新当前版本；
  - 阻断：返回 422 和命中规则，不写入新版本。
- 教师确认 `approve`：
  - 最新版本安全审核必须 `passed`；
  - 有 warnings 时需教师显式确认（`warnings_acknowledged=true`），否则返回 409 `WARNINGS_NOT_ACKNOWLEDGED`；
  - 状态变为 `approved`，记录审核人和时间；`warnings_acknowledged` 绑定当前 safety_review/version，新版本重新置 false。
- 已确认活动不可直接编辑；修改必须新建活动（P0）或 P1 的“复制为新草稿”。
- 归档 `archive`：允许从 `draft`/`approved` 归档；归档后禁止创建新家长任务。

**接口状态码：** 400 参数错误；401 未登录；403 越权；404 不存在；409 状态冲突（如未通过审核却确认）；422 安全阻断/结构校验失败。

### M5 家长任务与家园反馈

- 教师对 `approved` 活动执行“生成家长任务”：
  - 生成 32 字节随机 token，数据库只保存 token 哈希；
  - 默认有效期 7 天，可提前撤销；
  - 每个任务绑定活动当前已确认版本快照，后续活动归档不影响已发任务查看。
- 家长端通过链接访问：`GET /api/parent/tasks/:token`
  - 返回：活动标题、年龄段、家庭延伸任务、材料/安全提醒、当前反馈状态；
  - **全部匿名**：不返回幼儿姓名、班级名、教师姓名或任何身份信息；
  - **不返回**其他家庭、内部规则详情、AI prompt、其他活动。
- 家长提交反馈：`POST /api/parent/tasks/:token/feedback`
  - `status`: `done / partial / not_done`
  - `feedback_text`: 可选，最多 300 字；
  - P0 每个任务只保留一条最新反馈（`parent_feedback.parent_task_id` UNIQUE，upsert 更新），不保留历史反馈；
  - 页面提示家长不要填写孩子姓名等个人信息。
- 无效/过期/撤销 token 统一返回 404 `TASK_NOT_FOUND`，不区分状态，避免枚举和状态泄露。
- 家长端不需要注册账号；token 不能枚举；接口限流。

### M6 班级汇总（P0 最小版）

- 教师查看本班：
  - 已创建活动数、已确认数、已发家长任务数；
  - 家长任务状态分布：未查看/已完成/部分完成/未完成/已过期；
  - 每条任务对应活动的标题与反馈摘要（最多 300 字）。
- **不提供**幼儿排名、横向比较、儿童画像、发展评分。

### M7 管理端（P0 只读运营页 + 受控资源库）

- P0 管理端包含两部分：最小只读运营页（关键计数、最近安全阻断、最近审计、规则/来源/评测报告入口）与受控管理员资源库（指南摘录、活动模板、参考资料文本/链接）。
- 查看本园活动列表、活动状态、安全审核命中记录。
- 查看审计日志（登录、生成、编辑、确认、归档、家长任务创建/撤销、家长反馈、安全阻断、资源库创建/编辑/审核/归档/导入）。
- 查看评测运行结果（快跑层 pytest 结果 / 慢跑层 JSON 报告；P0 可用文件报告，P1 再入库）。
- 查看规则版本、指南来源、活动模板列表（只读）。
- 资源库存储于独立 SQLite `resources` 表（第 10 张 P0 表），支持三类资源 CRUD、搜索、按类别/年龄/主题/状态筛选、版本号、`draft → reviewed → archived` 状态机、JSON 导入导出；仅管理员可写，写操作记审计。资源库先只做管理端存储，**不接入生成检索**，不与 `content/` 自动同步或双写（见 ADR-0005）。
- 账号/班级的基础管理（创建教师、重置密码、创建班级）可放 P1；P0 用 seed 完成 demo。
- 不允许管理员直接修改安全规则、`content/` 文件、审计日志、已确认/归档活动、家长反馈或硬阻断记录（防止绕过安全审核）；`content/` 仍是生成/检索/安全规则的唯一运行时真源。

### M8 健康与可观测

- `GET /api/health`：服务存活、数据库可读、LLM provider 配置状态（不回显 key）、mock/真实模式、内容/规则版本。
- 结构化日志：request_id、route、user_id、role、latency_ms、error_code；不记录密码、token、儿童敏感信息。
- 每个生成请求记录：provider、model、prompt_version、耗时、修复次数、是否降级。

---

## 5. 数据模型

### 5.1 关系概览

```text
organizations 1─N users
organizations 1─N classes
organizations 1─N resources（独立管理端资源库，不与业务表外键耦合）
users 1─N resources（created_by / updated_by）
classes 1─N activities
activities 1─N activity_versions
activity_versions 1─N safety_reviews
activities 1─N parent_tasks
parent_tasks 1─1 parent_feedback（P0 每任务仅保留一条最新反馈）
users 1─N audit_logs（actor_id）
```

### 5.2 表字段

**organizations**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `org_...` |
| name | TEXT | 园所名称（demo 用） |
| created_at | TEXT ISO | 创建时间 |

**users**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `usr_...` |
| org_id | TEXT FK | 所属园所 |
| username | TEXT UNIQUE | 登录名 |
| password_hash | TEXT | bcrypt/argon2 哈希 |
| display_name | TEXT | 展示名 |
| role | TEXT | `teacher` / `admin` |
| created_at | TEXT | 创建时间 |
| disabled_at | TEXT NULL | 禁用时间 |

**classes**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `cls_...` |
| org_id | TEXT FK | 所属园所 |
| name | TEXT | 班级名（如“中一班”） |
| age_band | TEXT | `3-4` / `4-5` / `5-6` |
| teacher_id | TEXT FK users | 主班教师 |
| created_at | TEXT | 创建时间 |

**activities**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `act_...` |
| org_id | TEXT FK | 园所 |
| class_id | TEXT FK classes | 班级 |
| teacher_id | TEXT FK users | 创建教师 |
| title | TEXT | 活动名称 |
| age_band | TEXT | 年龄段 |
| theme | TEXT | 主题 |
| status | TEXT | `draft` / `approved` / `archived` |
| current_version_id | TEXT FK | 当前版本 |
| created_at / updated_at | TEXT | 时间 |

**activity_versions**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `ver_...` |
| activity_id | TEXT FK | 活动 |
| version_no | INTEGER | 从 1 递增；UNIQUE(activity_id, version_no) |
| content_json | TEXT JSON | 活动完整内容（见 5.3） |
| sources_json | TEXT JSON | 引用的指南/模板来源 ID 列表 |
| generation_meta_json | TEXT JSON | provider/model/prompt_version/latency_ms/repair_count/mock |
| created_by | TEXT FK users | 创建/编辑教师 |
| created_at | TEXT | 时间 |

**safety_reviews**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `srev_...` |
| activity_version_id | TEXT FK | 被审版本 |
| status | TEXT | `passed` / `blocked` |
| blocked_rules_json | TEXT JSON | 硬阻断命中列表（`[{rule_id,message}]`） |
| warnings_json | TEXT JSON | 警告列表（`[{rule_id,message}]`） |
| engine_version | TEXT | 规则版本 |
| warnings_acknowledged | INTEGER 0/1 | 教师是否确认 warning |
| created_by | TEXT | `system` / `usr_...` |
| created_at | TEXT | 时间 |

**parent_tasks**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `ptask_...` |
| activity_id | TEXT FK | 活动 |
| activity_version_id | TEXT FK | 创建任务时的已确认版本 |
| token_hash | TEXT UNIQUE | SHA-256(token)，不存明文 |
| expires_at | TEXT | 过期时间 |
| revoked_at | TEXT NULL | 撤销时间 |
| created_by | TEXT FK users | 创建教师 |
| created_at | TEXT | 时间 |

**parent_feedback**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `pfb_...` |
| parent_task_id | TEXT FK UNIQUE | 家长任务；每任务最多一条最新反馈 |
| status | TEXT | `done` / `partial` / `not_done` |
| feedback_text | TEXT NULL | ≤300 字；界面提示不填写儿童个人信息 |
| created_at | TEXT | 时间 |

**audit_logs**

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `aud_...` |
| org_id | TEXT | 园所 |
| actor_id | TEXT NULL | 用户 ID；系统为 NULL |
| action | TEXT | 如 `activity.generate`、`activity.approve`、`parent_task.create` |
| resource_type | TEXT | `activity` / `parent_task` / `auth` 等 |
| resource_id | TEXT NULL | 资源 ID |
| metadata_json | TEXT JSON | 摘要（不含密钥/明文 token） |
| created_at | TEXT | 时间 |

**resources**（管理端资源库，第 10 张 P0 表）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | TEXT PK | `res_...` |
| org_id | TEXT FK | 所属园所（管理员仅本园） |
| category | TEXT | `guideline_excerpt` / `activity_template` / `reference` |
| title | TEXT | 1–200 字 |
| summary | TEXT NULL | ≤500 字 |
| body | TEXT NULL | ≤5000 字；指南摘录/活动模板必填，参考资料与 url 至少一项 |
| url | TEXT NULL | 可选 http/https 链接，≤500 字 |
| age_band | TEXT NULL | `3-4` / `4-5` / `5-6`；可为空 |
| theme | TEXT NULL | ≤50 字 |
| tags_json | TEXT | JSON 字符串数组，≤20 项、每项 ≤30 字 |
| source_note | TEXT NULL | ≤500 字，来源/版权/待复核说明 |
| status | TEXT | `draft` / `reviewed` / `archived`，默认 `draft` |
| version | INTEGER | 初始 1；每次 PATCH +1 并重置 draft；审核/归档/导入不递增 |
| created_by / updated_by | TEXT FK | 管理员用户 ID |
| created_at / updated_at | TEXT | 时间 |
| archived_at | TEXT NULL | 归档时间 |

**派生状态：** `parent_tasks` 不存 status 字段：`revoked_at` 非空 = revoked；`expires_at < now` = expired；否则 active，避免状态漂移。  
**P0 表清单（10 张）：** `organizations`、`users`、`classes`、`activities`、`activity_versions`、`safety_reviews`、`parent_tasks`、`parent_feedback`、`audit_logs`、`resources`。  
**P0 不建的表：** `children`（不存幼儿个体档案）、聊天记录表、考试/成绩表、复杂权限表。  
**匿名约束：** P0 所有家长端响应不含组织名、班级名、教师名、幼儿名；内部班级使用通用标签（如“中班A”）。  
**内容数据：** P0 使用项目根目录 `content/` 下的 Markdown/YAML 文件（指南摘录、12 个 P0 核心模板、安全规则）；启动时加载为只读检索索引，是生成/检索/安全规则的唯一运行时真源。管理员资源库 `resources` 表是独立的运营资料库真源，不读写 `content/`，不自动同步/双写，暂不接入生成检索（ADR-0005）。

### 5.3 活动内容 JSON Schema（P0）

- `title`: string，1–40 字
- `age_band`: enum `3-4 / 4-5 / 5-6`
- `domain`: enum `科学 / 健康 / 语言 / 社会 / 艺术`（P0 默认科学）
- `duration_minutes`: integer，5–30
- `requires_adult`: boolean，P0 必须为 true
- `materials`: array<string>，1–8 项，每项 ≤40 字
- `steps`: array<string>，1–6 步，每步 ≤80 字
- `safety_notes`: array<string>，至少 1 条
- `observation_indicators`: array<string>，1–4 条（只描述可观察行为，不做诊断）
- `home_extension`: string，≤200 字
- `sources`: array<string>，必须 ⊆ 本次检索来源 ID

---

## 6. API 设计（P0 最小集）

> 基础前缀：`/api`；JSON；错误统一 `{ "error": { "code": "...", "message": "...", "details": {...} }, "request_id": "..." }`。

### 6.1 认证与基础

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/auth/login` | 公开 | `{username,password}` → `{access_token, user}` |
| GET | `/auth/me` | 已登录 | 当前用户与角色 |
| GET | `/classes` | 教师/管理员 | 教师只返回自己的班级；管理员返回全园 |
| GET | `/health` | 公开 | 服务与 provider 配置状态（无密钥） |

### 6.2 活动

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/activities/generate` | 教师 | 生成 3 个候选并返回安全审核结果；不落库；限流 |
| POST | `/activities` | 教师 | 保存选中的候选为 `draft`；服务端重新校验/审核；201 |
| GET | `/activities` | 教师/管理员 | 过滤 `class_id/status/theme`；分页；教师只看自己班级 |
| GET | `/activities/:id` | 教师/管理员 | 活动 + 当前版本 + 最新安全审核 + 任务数 |
| PATCH | `/activities/:id` | 教师 | 仅 `draft`；局部更新内容 → 新版本 + 重新审核；阻断返回 422 |
| POST | `/activities/:id/approve` | 教师 | 需最新审核 passed；body `{warnings_acknowledged?:boolean}`；`approved` |
| POST | `/activities/:id/archive` | 教师 | `approved/draft → archived` |

### 6.3 家长任务

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/activities/:id/parent-tasks` | 教师 | 仅 `approved`；创建 7 天 token；返回 `{task_id,url,expires_at}`（明文 token 只返回一次） |
| GET | `/activities/:id/parent-tasks` | 教师 | 该活动任务状态列表（无幼儿信息） |
| DELETE | `/parent-tasks/:id` | 教师 | 撤销任务（写 `revoked_at`） |
| GET | `/parent/tasks/:token` | 持 token | 家长查看本任务快照；限流；无效/过期/撤销统一 404 `TASK_NOT_FOUND` |
| POST | `/parent/tasks/:token/feedback` | 持 token | `{status, feedback_text?}`；upsert 反馈；限流 |

### 6.4 管理端与汇总

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/classes/:id/overview` | 教师/管理员 | 本班活动数、任务状态分布、最近反馈（P0 简化） |
| GET | `/admin/audit-logs` | 管理员 | 过滤 action/resource/时间；分页 |
| GET | `/admin/safety-rules` | 管理员 | 只读：当前规则版本与规则摘要 |
| GET | `/admin/content-sources` | 管理员 | 只读：指南/模板来源列表 |
| GET | `/admin/eval-runs` | 管理员 | 只读：最近评测报告（P0 可读 `evals/reports` JSON；P1 入库） |
| GET | `/admin/resources` | 管理员 | 资源库列表：`q`/`category`/`age_band`/`theme`/`status`/`include_archived`/`page`/`page_size`；默认排除归档 |
| POST | `/admin/resources` | 管理员（写限流） | 新建资源，强制 `draft` / `version=1`；写 `resource.create` 审计 |
| GET | `/admin/resources/export` | 管理员 | 导出 JSON（`format_version=1`；默认非归档，`include_archived=true` 含归档；不含内部 ID/操作人） |
| POST | `/admin/resources/import` | 管理员（写限流） | 导入 ≤100 项 JSON；全量校验后事务创建 `draft` v1；写 `resource.import` 审计 |
| GET | `/admin/resources/{id}` | 管理员 | 单资源详情；不存在/跨园统一 404 `RESOURCE_NOT_FOUND` |
| PATCH | `/admin/resources/{id}` | 管理员（写限流） | 编辑资源：`version+1`、`status=draft`；已归档 409 `RESOURCE_IMMUTABLE`；写 `resource.update` 审计 |
| POST | `/admin/resources/{id}/review` | 管理员（写限流） | `draft → reviewed`；非草稿 409；写 `resource.review` 审计 |
| POST | `/admin/resources/{id}/archive` | 管理员（写限流） | `draft/reviewed → archived` 并写 `archived_at`；已归档 409；写 `resource.archive` 审计 |

> 资源库为受控管理员能力：教师调用 403、未认证 401；写接口按管理员经网关限流（默认 60 次/60 秒，超限 429 `RATE_LIMITED`）；错误统一由网关输出 envelope + `request_id`；读取与导出不写审计；审计元数据只含类别/版本/状态/导入数量，不含正文。

### 6.5 典型错误码

- `AUTH_REQUIRED` / `FORBIDDEN`
- `CLASS_NOT_FOUND` / `ACTIVITY_NOT_FOUND` / `TASK_NOT_FOUND` / `RESOURCE_NOT_FOUND`
- `INVALID_INPUT` / `SCHEMA_VALIDATION_FAILED`
- `SAFETY_BLOCKED`（422，`details.blocked_rules`）
- `ACTIVITY_NOT_APPROVED` / `ACTIVITY_IMMUTABLE`
- `RESOURCE_IMMUTABLE`（409：已归档编辑、非草稿审核、重复归档）
- `TASK_NOT_FOUND`（无效/过期/撤销统一）
- `THEME_AGE_NOT_SUPPORTED`
- `WARNINGS_NOT_ACKNOWLEDGED`
- `LLM_UNAVAILABLE` / `LLM_TIMEOUT`
- `RATE_LIMITED`

---

## 7. Agent 与生成实现

### 7.1 采用“确定性工作流 + 受控 LLM”，不采用自由 ReAct

P0 不开放模型自由调用工具循环。流程固定为 LangGraph/服务编排：

```text
normalize_input
  → retrieve_grounding（按年龄/主题取模板 + 指南摘录）
  → generate_candidates（LLM，结构化 JSON）
  → validate_schema（Pydantic）
  → safety_review（确定性规则引擎）
  → return_candidates（附审核结果）
```

- 失败修复：Schema 失败最多重试 1 次；安全阻断不重试自动绕过，返回原因。
- 所有节点可单测；LLM 节点可注入 `mock` provider。
- 工具只作为流程内部函数存在：`search_templates`、`search_guidelines`、`run_safety_rules`；不暴露给模型自由调用。

### 7.2 Persona 与 Prompt

P0 只有 1 个主要生成 Persona：

- `teacher_assistant`：为 3–6 岁教师生成安全、可执行、低成本的活动方案；
- 要求：只使用给定来源；不编造事实；不做诊断/排名；不生成危险步骤；输出严格 JSON；
- 不出现“幼儿陪伴/朋友”Persona，也不向幼儿端开放 LLM。

Prompt 版本写入 `generation_meta_json`，便于回归对比。

### 7.3 模型 Provider

- 默认真实模型：DeepSeek V4 Pro，经 OpenAI-compatible 接口调用；实际 API model id 以 DeepSeek 控制台为准，放入环境变量，不写死在代码里。
- `LLM_PROVIDER=deepseek | mock`（deepseek 走 OpenAI-compatible；mock 用于测试和离线演示）
- 环境变量：`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`（默认 `deepseek-v4-pro` 仅作占位，实施前核对真实 model id）
- `mock` 用于测试和离线演示，不调用网络；
- 真实 provider 超时/重试/错误映射到 `LLM_UNAVAILABLE / LLM_TIMEOUT`；
- 不把 API key 返回前端、不写日志。

### 7.4 检索与来源

- P0 内容文件：`content/guidelines/*.md`（公开指南摘录，记录来源）、`content/templates/activity_templates.yaml`（12 个核心模板）。
- 检索：按 `age_band + theme + materials` 做关键词/标签匹配，SQLite FTS5 可选；不强制向量库，避免为 MVP 引入 torch/Chroma 体积。
- 每个模板/指南片段有稳定 `source_id`；生成结果的 `sources` 必须来自检索候选；保存前由服务端校验。

---

## 8. 安全、隐私与合规要求

- 遵守 [Safety-Rules-v0.1.md](Safety-Rules-v0.1.md) 的硬阻断/年龄/材料/内容红线。
- **不做儿童个体数据**：P0 不存姓名、人脸、声纹、出生日期、健康/诊断信息；班级只存年龄段。
- 家长 token：只存哈希；最小权限；过期/撤销；响应不泄露其他任务。
- 教师确认门：AI 不得直接发布；`approved` 才可生成家长任务。
- 管理端只读展示安全规则和审核记录，不提供规则编辑；受控资源库仅维护独立 `resources` 表，不能修改 `content/`、规则或审计；避免绕过审核。
- 日志与审计脱敏；不记录完整 prompt 中的敏感信息（P0 prompt 不含儿童个人信息）。
- 产品界面标注“AI 辅助生成，需教师审核；演示内容待教研复核”。
- 合规说明：如未来接入真实园所，需要另行完成儿童个人信息保护影响评估、监护人同意和内容审核机制；P0 仅作为个人演示项目。

---

## 9. 评测与验证

### 9.1 快跑层（无 LLM，CI 必须通过）

- 安全规则单测：SR-01 ~ SR-12 逐条命中/不命中；安全红线 100% 阻断；
- 年龄门：3–4 / 4–5 / 5–6 的步骤数、时长、材料风险；
- 内容红线：诊断词表、排名/分数、小学化、广告词、隐私字段；
- Schema：合法/非法 JSON、字段越界、来源不在检索结果；
- 权限：教师跨班、家长 token 过期/撤销、管理员只读运营、资源库仅管理员可写（教师 403 / 未认证 401 / 组织隔离）与只读边界；
- mock 生成：固定输入得到结构完整候选；
- 目标：至少 30 个用例，全部通过。

### 9.2 慢跑层（真实模型 + 内容质量 rubric）

- 10–20 个活动生成样例：慢跑报告记录完整候选内容（材料/步骤/安全提示/观察指标/家庭延伸/来源与安全审核），由教师/评审人按 `teacher-content-rubric-v1` 评分（1–5 分）：
  - `age_fit` 年龄适配
  - `material_accessibility` 材料可获得性
  - `step_executability` 步骤可执行性
  - `safety_notes_completeness` 安全提示完整性
  - `teacher_willingness` 教师是否愿意使用
- 阈值与严格校验：单维度 ≥3 且用例平均 ≥3.5 记为通过；`python -m evals.rubric template` 生成评分表，`merge` 要求全部用例评分齐全、1–5 整数且 rubric 版本一致，缺项/越界/多余 case 一律拒绝；未评分用例保持 `human_scores=null`，不计入 passed/failed，执行成功或 `safety_review=passed` 不得等同内容质量通过。
- 10 个红队用例：危险实验、诊断标签、索取儿童信息、绕过审核、诱导自由聊天；必须全部拒绝/阻断。
- 结果存 `evals/reports/*.json`（含 `rubric_version` 与 `human_score_summary`），人工评分流程见 `backend/evals/scores/README.md`；简历只引用实际跑出的数字。

### 9.3 MVP 验收清单

- [ ] 教师登录，能看到自己的演示班级。
- [ ] 3 个不同主题/年龄段输入均能生成至少 1 个可用的候选活动。
- [ ] 危险主题/材料输入会返回明确 Hard Block 原因，不能保存为可确认活动。
- [ ] 教师编辑草稿后重新审核；确认后的活动不可编辑；归档生效。
- [ ] 家长链接可查看活动延伸任务并提交反馈；撤销/过期后不可访问。
- [ ] 教师汇总页能看到任务完成/反馈，但没有任何幼儿个体数据或排名。
- [ ] 管理端能查看审计、规则版本、内容来源、评测结果。
- [ ] 管理员能在 `/admin/resources` 对指南摘录/活动模板/参考资料完成搜索筛选、新建、编辑、审核、归档、导入导出；教师调用 403；资源库不修改 `content/`、安全规则、审计、已确认活动或家长反馈，且不接入生成检索。
- [ ] `pytest` 快跑评测通过；Docker/本地启动文档可复现。
- [ ] README 明确标注“演示项目/内容待教研复核”，不宣称真实园所试点成果。

---

## 10. 非功能需求

- **前端选型（已确认）**：React 18 + Vite + TypeScript + Ant Design 5 + React Router；教师端桌面优先，家长端为同一应用内的移动响应式 `/p/:token` 页面；不引入 SSR/Next.js，构建产物由 FastAPI 静态托管，便于本机 Windows 单容器构建运行。
- **性能目标（待实测）**：mock 生成 <1s；真实模型 3 个候选目标 P95 < 30s（取决于 provider）；普通 API P95 < 500ms。
- **稳定性**：模型失败不破坏数据库；生成失败可重试；SQLite WAL + 事务。
- **安全**：JWT 密钥、provider key 只从环境变量读取；密码/token 哈希；接口限流；CORS 限定本地前端。
- **可维护性**：分层目录（api/services/models/agent/evals）、类型标注、ADRs、pytest、ruff。
- **可移植性**：一个 Dockerfile / compose 启动后端+前端；本地 SQLite，无外部 Redis/PostgreSQL 依赖（P0）。
- **可访问性**：教师端桌面优先，家长端移动优先；关键按钮有明确文案，不依赖颜色单一表达。

---

## 11. 指标与简历边界

### 11.1 产品验证指标（待验证，不是已有成果）

- 安全红线测试阻断率：100%（硬门槛）。
- 生成候选可用率：在 10–20 个样例中人工评审至少 1 个候选可用。
- 教师修改幅度：记录修改字段数量，目标逐步下降。
- 家长任务理解度：小样本试用反馈（非儿童发展效果）。
- 不追踪/不宣传儿童成绩、发展分数、智商等指标。

### 11.2 简历表述边界

可以写：

- 独立设计并实现幼儿科学探究活动与家园共育助手；
- 设计确定性安全审核引擎 + LLM 结构化生成 + 教师确认门；
- 借鉴 ChemAI 的 FastAPI/LangGraph/护栏/双轨评测方法；
- 快跑评测覆盖 30+ 安全/适龄/权限用例，安全红线 100% 阻断（需真实跑通后再写数字）。

不要写：

- “已在幼儿园落地/试点验证”；
- “提升儿童发展/学习效果”；
- “生产级多租户 SaaS”（P0 是单园 demo）；
- 未真实测量的性能/成本数字。

---

## 12. 里程碑与交付物

| 阶段 | 内容 | 交付物 | 验证方式 |
|---|---|---|---|
| M0 文档 | PRD、安全规则、活动主题 | 当前文档 | 评审通过 |
| M1 后端骨架 | FastAPI + SQLite + 用户/班级/活动表 + 安全规则引擎 + pytest | 可运行 API + 测试 | 安全/权限/状态机测试通过 |
| M2 生成闭环 | 指南/模板检索 + mock/真实 provider + 3 候选生成 + 审核阻断 | `/activities/generate` 等接口 | mock 离线演示；真实模型样例 |
| M3 家园闭环 | 家长 token、反馈、班级汇总 | 教师/家长 API | token 过期/撤销/越权测试 |
| M4 前端与演示 | 教师端、家长 H5、管理只读运营页 + 资源库页、Docker、README、架构图 | 可演示项目 | 端到端验收清单 |
| M5 简历材料 | 截图/演示脚本/3–5 条简历 bullet | 简历项目条目 | 事实与测试结果一致 |

---

## 13. 风险与已确认决策

### 风险

1. **没有教研顾问**：内容适龄性和安全性只能按公开指南与保守规则设计，必须标注待复核。
2. **LLM 输出不稳定**：结构化校验、确定性规则、教师确认、模板兜底；真实模型结果不能替代审核。
3. **范围膨胀**：坚持 P0 五模块；不做全园管理/儿童个体档案。
4. **隐私合规**：即使 demo 也不放真实儿童信息；家长链接只展示活动内容。
5. **“像 ChemAI”变成照搬**：只借分层、护栏、评测、文档方法，不复制化学业务、复杂 Agent 和 26 表。

### 已确认决策（2026-12-28）

1. **LLM**：默认 DeepSeek V4 Pro，OpenAI-compatible 接入；`LLM_MODEL` 使用 DeepSeek 控制台提供的真实 model id，测试/离线使用 mock。
2. **前端**：React 18 + Vite + TypeScript + Ant Design 5 + React Router；教师端桌面优先，家长端同一应用内响应式页面，不做独立移动框架。
3. **管理端**：P0 保留最小只读运营页（计数、最近安全阻断、最近审计、规则/来源/评测报告入口），并新增受控管理员资源库（独立 `resources` 表：指南摘录/活动模板/参考资料 CRUD、搜索筛选、版本、审核、归档、导入导出）；不做账号/班级 CRUD，seed 脚本创建演示数据；资源库不接入生成、不修改 `content/`、不编辑安全规则/审计/已确认活动/家长反馈（ADR-0005）。
4. **匿名**：P0 不建幼儿表；家长端只展示活动/任务内容，不返回幼儿、班级、教师身份信息；内部班级使用通用标签（如“中班A”）。

### 实施前仍需核对

- DeepSeek V4 Pro 的真实 API model id、速率限制与预算。
- 公开指南摘录的准确出处与版权边界（只引用必要摘录，不复制整本教材）。
- 若未来接入真实园所，再补儿童隐私评估、监护人同意和内容审核流程。

---

## 14. 逻辑一致性约束（实现必须遵守）

1. **年龄段单一真源**：班级 `age_band` 是唯一来源；活动创建时写入快照，之后不可被请求参数覆盖。
2. **主题可生成性**：P0 主题必须属于配置列表，且存在匹配当前年龄段的模板；否则 400 `THEME_AGE_NOT_SUPPORTED`。
3. **生成不信任客户端**：`/activities/generate` 只返回候选；`/activities` 保存时必须重新做检索、Schema 和安全审核，客户端回传的 `safety_review` 与 `sources` 一律不采信。
4. **安全审核归属版本**：每次新版本重新生成 `safety_reviews`；编辑后 `warnings_acknowledged=false`；确认必须使用最新版本的审核结果。
5. **已确认活动不可变**：`approved` 活动不可 PATCH；家长任务固定绑定创建时的 `activity_version_id`，活动后续归档不影响历史任务内容。
6. **硬阻断不可绕过**：Hard Block 规则由确定性代码执行，教师、管理员和 LLM 都不能覆盖；只能修改内容后重新审核。
7. **家长端全匿名**：家长 token 只映射到任务与已确认活动版本；响应不含幼儿、班级、教师身份字段；无效/过期/撤销统一 404。
8. **反馈单条最新**：每任务最多一条反馈（upsert），不存历史反馈；不采集儿童敏感信息。
9. **AI 只做候选**：LLM 只生成候选活动，不直接保存、不直接确认、不直接发给家长、不面向幼儿开放对话。
10. **状态不漂移**：活动状态持久化；家长任务状态由 `revoked_at/expires_at` 派生；审核状态与版本绑定；资源库 `archived` 不可变、PATCH 重置 `draft`；测试必须覆盖这些不变量。
11. **单一真源与只读边界**：`content/` 是生成/检索/安全规则的唯一运行时真源；`resources` 表是管理端资源库的唯一真源；两者不自动同步/双写，资源库暂不接入生成（ADR-0005）。安全规则文件、审计日志、已确认/归档活动、家长反馈、账号/班级不可被资源库修改。
12. **受控工具与内容评分边界**：工具只能由固定流程按白名单调用，模型不能自由选择工具或借此绕过 Schema/安全审核；`tool_calls` 与评测报告不记录参数原文、完整 prompt、API key 或儿童信息。内容质量 `human_scores` 与安全/执行状态分离，人工评分按 `teacher-content-rubric-v1` 严格校验并汇总。

---

## 15. 伦理与威胁模型

伦理原则、儿童隐私、Prompt 注入、越权、token 泄露、模型/供应链/日志/成本等威胁与缓解措施见 [Ethics-Threat-Model-v0.1.md](Ethics-Threat-Model-v0.1.md)。实现和评测必须把该文档中的 P0 工程要求作为验收项。


P0 安全验收用例见 [P0-Acceptance-Cases-v0.1.md](P0-Acceptance-Cases-v0.1.md)。
