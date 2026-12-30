# Design

## Context

当前生成流程为 LangGraph 固定 6 节点；检索与安全审核直接调用服务函数，没有工具层与调用痕迹。现有慢跑报告只记录候选标题与 `safety_review`，`human_scores` 永远为 null，无法进行教师视角内容质量评分。既有 spec `activity-generation` 明确禁止自由 ReAct/多 Agent/模型可调用工具，因此工具层必须由固定流程编排、服务端白名单执行，模型不参与工具选择。

## Decisions

### 1. 受控 ToolRegistry（不开放模型自由工具调用）

`backend/app/agent/tools.py`：

- `ToolRegistry(content_pack)` 注册白名单工具，`invoke(name, trace, **kwargs)` 仅允许已注册名称，记录 `{name, status, latency_ms}` 到每请求 `trace`；未知工具抛出 `ToolError`。
- 工具：
  1. `search_activity_templates(age_band, theme, materials)` → 使用 `content_pack.retrieve` 选择模板，返回模板数据或 `None`；
  2. `search_guideline_excerpts(age_band, theme)` → 返回指南摘录与 `guide:*` 来源 ID；
  3. `get_age_gate_rules(age_band)` → 返回该年龄段步骤/时长限制；
  4. `validate_activity_candidate(run_candidate, age_band, allowed_source_ids)` → 包装 `validate_content`+`validate_sources`，返回 `{ok, content, errors}`；
  5. `check_safety_rules(candidate, age_band)` → 包装确定性 `review_safety`，返回安全审核 schema。
- `graph.py` 固定节点调用顺序：`retrieve_grounding` 调用工具 1/2/3，`validate_schema` 对每个候选调用工具 4，`safety_review` 对每个候选调用工具 5；`normalize_input` 初始化 `tool_calls=[]`；`build_response` 将 `tool_calls`（仅 name/status/latency_ms）写入 `meta.tool_calls`。模型仍只收到最终 grounding 数据，不接触工具协议；工具不可绕过确定性安全门。
- 检索/校验/审核行为与现有实现保持等价，现有候选输出与错误码/错误消息不变；仅新增 `meta.tool_calls`。

### 2. 内容质量 rubric

`backend/evals/rubrics/teacher_content_rubric_v1.yaml`：

- `rubric_version: teacher-content-rubric-v1`，5 个维度（key/name/description）：`age_fit` 年龄适配、`material_accessibility` 材料可获得性、`step_executability` 步骤可执行性、`safety_notes_completeness` 安全提示完整性、`teacher_willingness` 教师是否愿意使用；1–5 分。
- 阈值：单维度 ≥3 且用例平均 ≥3.5 记为通过；全部维度必须评分（严格模式），不接受缺失/额外维度、非整数、越界或未知 rubric 版本。

`backend/evals/rubric.py`：

- `load_rubric()` 加载并校验 YAML。
- `build_score_template(report, rubric)` 生成评分表（每个用例一个条目，维度初始为 null，含 rater 字段占位）。
- `validate_scores_document(doc, report, rubric)` 严格校验 `report` 文件名、`rubric_version`、`rater`、case 集合与每个 case 的 5 个分数/可选 notes（≤500 字）。
- `apply_scores(report, doc, rubric)` 返回新报告副本：写入每个 case 的 `human_scores`（维度分数+notes），生成 `human_score_summary`（`total_cases`、`scored_cases`、`unscored_cases`、`passed_cases`、`failed_cases`、`overall_average`、各维度 `average`、`thresholds`、`rubric_version`）。
- CLI：`python -m evals.rubric template --report <slow.json> --output <scores.yaml>`；`python -m evals.rubric merge --report <slow.json> --scores <scores.yaml> --output <scored-slow.json>`。

### 3. 慢跑报告扩展

- 每个候选记录完整内容字段（title/age_band/domain/duration_minutes/requires_adult/materials/steps/safety_notes/observation_indicators/home_extension/sources/safety_review），以便评分者查看内容；不记录 prompt/API key/原始响应全文。
- 报告顶层新增 `rubric_version` 与 `human_score_summary`（初始 `scored_cases=0`、`overall_average=null`）；保留 `human_scores=null` 与 `status=completed` 语义。
- 管理员 `/api/admin/eval-runs` 无需修改，继续读取报告 JSON。

### 4. 验证策略

- 单测：工具白名单/调用痕迹/生成响应 meta；rubric 加载、模板、严格校验、merge 汇总与 CLI；慢跑报告新字段与不泄露 prompt/key。
- 全量 pytest 通过；真实 DeepSeek 单次生成确认 `meta.tool_calls` 不再为 mock 专用且候选仍 3 个 passed（如时间允许重跑真实慢跑生成带完整候选内容的新报告）。
- 人工 rubric 分数仍由人填写；不把 AI 自评当人工评分。

## Risks / Trade-offs

- 工具调用是固定流程编排而非模型自主工具选择，这是为了遵守 `activity-generation` 的安全边界；文档如实说明，不宣称具备自由 Tool Calling/MCP。
- 慢跑报告体积随完整候选内容增大；仅包含已校验候选内容，不含 prompt/密钥，保持可审查。旧版报告仍兼容，新报告才有完整候选字段与 rubric 元数据。
