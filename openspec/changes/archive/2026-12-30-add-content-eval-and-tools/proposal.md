# Proposal

## Why

对标 ChemAI 的方法论，LittleSprout 目前只有安全/结构评测与固定节点，缺少两块：1）教师视角的内容质量 rubric 与可执行的评分/汇总流程，慢跑报告只有 `human_scores=null`；2）显式的受控 Tool 调用层与调用痕迹，面试/演示时难以体现工具编排能力。需要在不破坏“模型只生成候选、确定性安全门权威、无自由 ReAct/多 Agent”的前提下补齐。

## What Changes

- 新增受控服务端 Tool 层 `backend/app/agent/tools.py`：`ToolRegistry` 白名单注册 5 个工具（`search_activity_templates`、`search_guideline_excerpts`、`get_age_gate_rules`、`validate_activity_candidate`、`check_safety_rules`），由固定 LangGraph 流程调用，模型不能自由选择工具或绕过安全门；生成响应 `meta.tool_calls` 返回工具名/状态/耗时摘要（不含参数、prompt、原文）。
- 新增教师视角内容质量评测：
  - `backend/evals/rubrics/teacher_content_rubric_v1.yaml`：沿用 PRD §9.2 五个维度（年龄适配、材料可获得性、步骤可执行性、安全提示完整性、教师是否愿意使用），1–5 分，阈值 `min_dimension_score=3`、`min_average_score=3.5`。
  - `backend/evals/rubric.py` + CLI：`template` 生成评分表、`merge` 严格校验全部用例已评分后写入报告 `human_scores` 与 `human_score_summary`（各维度均值、总分均值、通过/未通过数、阈值），缺项/重复/越界/错误 rubric 版本一律拒绝。
- 扩展慢跑报告：记录完整候选内容字段（材料/步骤/安全提示/观察指标/家庭延伸/来源等）与 `rubric_version`、`human_score_summary`，供 rater 真正基于内容评分；仍不写 system prompt、API key 或密钥。
- 更新架构、PRD 评测章节、README、验收映射、演示/简历材料；执行真实 DeepSeek 工具化生成验证与（如执行）新的慢跑报告。
- OpenSpec 变更归档并通过严格校验。

**不在本变更范围：** 模型自由选择/并行调用工具、外部 MCP/网页工具、多 Agent、自动 LLM 判分替代人工 rubric、将人工评分自动写死为高分、修改安全规则/硬阻断语义。

## Capabilities

### New Capabilities

- `content-evaluation`: 教师视角内容质量 rubric 定义、评分表生成、严格评分合并与汇总指标；不改变安全审核与 Schema 校验。

### Modified Capabilities

- `activity-generation`: 新增“受控工具层与调用痕迹”要求（固定流程调用白名单服务端工具并记录 `meta.tool_calls`，仍禁止模型自由调用工具/绕过安全门）。
- `evaluation-reports`: 慢跑报告增加完整候选内容、`rubric_version` 与 `human_score_summary`；报告仍可被管理员只读查看。

## Impact

- 后端：`app/agent/tools.py`、`app/agent/graph.py`、`evals/runner.py`、`evals/rubric.py`、`evals/rubrics/teacher_content_rubric_v1.yaml`、`evals/scores/README.md`；新增测试。
- 文档：`docs/Architecture-v0.1.md`、`docs/PRD-v0.2.md`（§9 评测）、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、`docs/Resume-Demo-v0.1.md`、`docs/Resume.md`。
- 数据/安全：无数据库表结构变化；不改 `content/`、安全规则、硬阻断逻辑、API 权限/限流/错误格式；`meta.tool_calls` 与报告不包含 prompt/API key/儿童信息。
