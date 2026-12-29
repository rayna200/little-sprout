# LittleSprout / 芽芽科学 — Project Instructions

## Agent skills

### Issue tracker

本地 Markdown issue tracker：`.scratch/<feature-slug>/`（尚未确定 GitHub remote）。See `docs/agents/issue-tracker.md`.

### Triage labels

默认五角色：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。See `docs/agents/triage-labels.md`.

### Domain docs

单上下文布局：根目录 `GLOSSARY.md` + `docs/adr/`。See `docs/agents/domain.md`.

## 项目定位

面向 3–6 岁幼儿园教师的科学探究活动生成、安全审核与家园共育助手。

- 当前阶段：产品/架构/内容设计，尚未开始业务代码。
- 目标：个人简历项目 / 可演示 MVP。
- 参考 ChemAI 的方法、分层和评测，但**不复制**其化学领域内容、考试闭环和复杂 Agent。

## 目录与内容边界

- 项目根：`F:\little-sprout`
- `docs/`：PRD、技术架构、安全规则、伦理与威胁模型、验收用例、ADR。
- `docs/adr/`：架构决策记录；改动架构前先读相关 ADR。
- `content/`：**所有幼儿领域内容只放在这里**（指南摘录、活动模板、安全规则数据等）；不放进 Alice 或 ChemAI 目录，不写代码，不采集真实儿童信息。
- `openspec/`：OpenSpec 规格与变更；初始化配置为 `schema: spec-driven`、语言 zh。
- `.agents/skills/`、`.zcode/skills/`：OpenSpec 工作流技能（`openspec-propose` / `apply-change` / `archive-change` 等），两处各一份。
- `.scratch/`：本地 issue tracker：`.scratch/<feature>/spec.md`、`issues/NN-*.md`。
- `backend/`、`frontend/`：尚未创建，按 [Architecture v0.1](docs/Architecture-v0.1.md) 实施时再建。

## 先读什么

改任何东西前先读：

1. `docs/PRD-v0.2.md`（产品定义、边界、状态机、API、逻辑一致性约束）
2. `docs/Safety-Rules-v0.1.md`
3. `docs/Ethics-Threat-Model-v0.1.md`
4. `docs/P0-Acceptance-Cases-v0.1.md`
5. `docs/Architecture-v0.1.md`
6. `docs/Content-Model-v0.1.md`
7. `GLOSSARY.md` 与相关 `docs/adr/`

## 不可违反的边界

- 幼儿没有独立账号、没有自由 AI 聊天、没有 AI 陪伴；AI 只服务教师和家长。
- P0 不建 `children` 表，不采集幼儿姓名、人脸、声纹、生日、住址、健康/诊断信息。
- 家长端全部匿名：响应不包含幼儿、班级、教师、组织身份信息。
- 安全 Hard Block 由确定性代码执行，教师/管理员/模型都不能覆盖。
- 活动必须经教师确认后才可生成家长任务；已确认活动不可修改。
- LLM 只生成候选，不直接保存/确认/发布；生成/保存都需服务端重新校验。
- 不做考试、排名、错题本、BKT/CAT/FSRS、小学化内容、儿童发展诊断。
- 不复制教材/绘本全文；公开指南只做必要短摘录并标注来源。
- 真实模型 provider 默认 DeepSeek V4 Pro（OpenAI-compatible），mock 用于测试；密钥只走环境变量，不写日志/不提交。

## OpenSpec 工作流

- 规格变更使用 OpenSpec：先 proposal/change，再 tasks；不直接悄悄改已确认的 PRD/契约。
- 当前 `openspec/` 已由 `openspec init --tools zcode --language zh --scope project` 初始化；由于本机访问 GitHub 失败，`.agents/skills/` 使用了本机已有 OpenSpec 通用技能副本。
- 进入编码阶段前，先创建第一个 OpenSpec change（如 `add-p0-foundation`），再按 tasks 实施。

## 编码/实现准则

行为准则，用于减少 LLM 编码中的常见错误；与项目特定规则冲突时，以项目特定规则为准。

**取舍：** 这些准则倾向于谨慎而非速度；对琐碎任务可自行判断。

### 1. Think Before Coding

**不要假设。不要隐藏困惑。明确说明取舍。**

实现之前：
- 显式陈述假设；不确定时先问。
- 存在多种解释时，全部列出——不要静默选择一种。
- 如果存在更简单的方案，就说出来；有理由时明确反对。
- 如果不清楚，停下来，指出困惑之处并提问。

### 2. Simplicity First

**用最少的代码解决问题，不做投机性设计。**

- 不做超出要求的功能。
- 不为一次性代码引入抽象。
- 不加未被要求的“灵活性”或“可配置性”。
- 不为不可能发生的场景写错误处理。
- 如果写了 200 行而 50 行就能完成，就重写到 50 行。

问自己：“资深工程师会觉得这过度复杂吗？”如果会，就简化。

### 3. Surgical Changes

**只做必要改动，只清理自己造成的问题。**

编辑既有代码时：
- 不“顺便改进”相邻代码、注释或格式。
- 不重构没有坏掉的东西。
- 匹配现有风格，即使你会用不同写法。
- 如果发现无关的死代码，提出来——不要删除。

你的改动产生孤儿代码时：
- 删除因你的改动而不再使用的 import、变量和函数。
- 不删除既有的死代码，除非被要求。

检验标准：每一行改动都能直接追溯到用户请求。

### 4. Goal-Driven Execution

**定义成功标准，循环执行直到验证通过。**

把任务转化为可验证目标：
- “添加校验” → “为非法输入写测试，再让它们通过”
- “修复 bug” → “写能复现该 bug 的测试，再让它通过”
- “重构 X” → “确保重构前后测试都通过”

多步任务先给出简短计划：

```text
1. [步骤] → 验证：[检查]
2. [步骤] → 验证：[检查]
3. [步骤] → 验证：[检查]
```

清晰的成功标准让你可以独立循环推进；模糊标准（“让它能用”）需要反复澄清。

**这些准则生效的表现：** diff 中更少不必要改动、更少因过度设计返工、澄清问题出现在实现之前而不是出错之后。

### 项目特定补充

- 写代码前确认与 PRD/ADR 一致；如冲突，先更新文档并说明，不要静默偏离。
- P0 验收用例（`docs/P0-Acceptance-Cases-v0.1.md`）是完成标准；快跑层测试逐条对应 SEC/INJ/ACL/FUNC。

## Environment notes

- GitHub is not directly reachable from this machine. Before running `gh` (or any GitHub API call), set the proxy: `HTTPS_PROXY=http://127.0.0.1:7897` and `HTTP_PROXY=http://127.0.0.1:7897`. Git operations to github.com already have a scoped proxy rule in global git config.
- `gh` 2.105.0 is installed at `C:\Users\hp\AppData\Local\Programs\gh-cli\bin` and is on the user PATH.

<!-- gbrain:brain-first:begin -->
## GBrain memory (project brain)

This project has a GBrain brain. Check it before answering from files alone.

- Before answering questions about prior decisions, plans, or what was said, use the `gbrain` MCP tools `recall`, `search`, `query`, then read the best hit with `get_page`. Without MCP, the CLI equivalents are `gbrain recall "<text>"`, `gbrain query "<question>"`, `gbrain get <slug>`.
- When the user states a durable fact, preference, or decision, save it with `remember` (or `gbrain remember "<fact>" --entity <slug> --provenance <source>`).
- Facts saved to this brain are readable by every agent connected to it. Mark local-only facts private.
- Keep these markers; remove the block when gbrain is no longer used.
<!-- gbrain:brain-first:end -->

<!-- gstack:begin harness-routing -->
## gstack skills
gstack's engineering workflows (code review, QA, debugging, security audit, plan review, shipping) are installed here. For a coding, review, test, plan or release task, read `C:\Users\hp\.agents\skills\gstack\SKILL.md`, pick the one skill whose line matches, then read and follow that skill. Load nothing else up front.
<!-- gstack:end harness-routing -->
