# demo-runbook-resume Specification

## Purpose

提供可重复执行、不泄漏敏感信息的端到端演示脚本，以及基于实际测试结果的演示 runbook 与简历材料，明确“演示项目/内容待教研复核/未做真实园所试点或真实模型联网验证”的表述边界。

## Requirements

### Requirement: 端到端演示脚本
`python -m scripts.demo_flow --base-url <url>` SHALL 对运行中的服务顺序执行：`GET /api/health`、教师登录、获取班级列表、mock 生成 3 候选、保存通过候选为草稿、确认活动（warnings_acknowledged=true）、创建家长任务、家长匿名查看任务、提交反馈、班级 overview、管理员 overview/eval-runs 检查，以及管理员资源库创建（draft v1）→编辑（version 2/draft）→审核（reviewed）→导出确认包含→归档（archived）；全部成功时返回退出码 0 并输出 JSON 摘要（包含活动/任务/资源 ID、候选数、各项状态），失败时输出明确错误且返回非 0。脚本 MUST NOT 在输出/日志中打印密码、JWT、家长 token、完整 prompt、API key 或资源正文。

#### Scenario: 完整演示流程成功
- **WHEN** 对已启动并 seed 的服务运行演示脚本
- **THEN** 所有步骤（含资源库创建/编辑/审核/导出/归档）返回预期成功状态，退出码 0，摘要不含密码/token/JWT/资源正文

#### Scenario: 服务不可用或步骤失败
- **WHEN** 服务未启动或某个步骤返回错误
- **THEN** 脚本输出明确错误信息并返回非 0 退出码

### Requirement: 演示截图与浏览器 E2E 证据
项目 SHALL 在 `docs/screenshots/` 保存来自本地运行应用的脱敏演示截图（至少覆盖登录、教师活动、管理只读页、资源库与家长匿名页），并在 `docs/Resume-Demo-v0.1.md` 中引用截图、记录实际执行的浏览器 E2E 范围与结果；截图与记录 MUST NOT 包含真实儿童信息、密码、JWT、API key、家长明文 token 或完整 prompt。

#### Scenario: 截图证据可查阅
- **WHEN** 阅读 `docs/Resume-Demo-v0.1.md` 的截图章节
- **THEN** 能通过相对路径打开 `docs/screenshots/` 中的截图，且文档如实列明已验证与未验证的边界

### Requirement: 演示 runbook 与简历材料边界
`docs/Resume-Demo-v0.1.md` SHALL 包含：项目定位与架构摘要、演示 runbook（本地 mock 与 Docker 命令）、已验证事实（测试数量、构建结果、快跑评测用例数、能力 spec 统计）、“未验证/不得宣称”清单（真实园所试点、真实 DeepSeek model id/成本/质量、Docker 未在本机实测、内容待教研复核、慢跑人工评分未做），以及 3–5 条仅基于事实的简历 bullet 草稿；MUST NOT 把待验证假设写成已发生成果。

#### Scenario: 文档包含事实与边界声明
- **WHEN** 阅读 `docs/Resume-Demo-v0.1.md`
- **THEN** 包含本地/Docker 演示命令、实际测试结果与明确的未验证清单，无“已试点/提升儿童发展/生产级 SaaS”等禁止表述
