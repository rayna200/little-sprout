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

- **Think Before Coding**：陈述假设；有歧义先问；指出更简单的方案。
- **Simplicity First**：最小实现；不加未要求的抽象、配置和依赖。
- **Surgical Changes**：只改必要文件；不顺手重构无关代码。
- **Goal-Driven Execution**：先定义可验证成功标准，再实现；P0 验收用例是完成标准。
- 写代码前确认与 PRD/ADR 一致；如冲突，先更新文档并说明，不要静默偏离。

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
