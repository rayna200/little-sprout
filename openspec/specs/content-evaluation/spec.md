# content-evaluation Specification

## Purpose

为 LittleSprout 提供教师视角的内容质量评测能力：定义可版本化的 rubric 维度与阈值，基于慢跑报告生成评分表，对人工评分进行严格校验并汇总各维度/通过率，同时与安全评测、Schema 校验保持分离。

## Requirements

### Requirement: 教师内容质量 rubric 定义
系统 SHALL 提供版本化 YAML rubric（`teacher-content-rubric-v1`），至少包含 `age_fit`（年龄适配）、`material_accessibility`（材料可获得性）、`step_executability`（步骤可执行性）、`safety_notes_completeness`（安全提示完整性）、`teacher_willingness`（教师是否愿意使用）五个 1–5 分维度，以及单维度最低分阈值 3 与用例平均分阈值 3.5；缺失维度、重复 key 或非法阈值 MUST 被配置校验拒绝。

#### Scenario: 默认 rubric 可加载且维度完整
- **WHEN** 评测代码加载默认内容质量 rubric
- **THEN** 返回 5 个唯一维度、1–5 分量表与阈值 3/3.5，可被报告与评分 CLI 复用

#### Scenario: 非法 rubric 配置被拒绝
- **WHEN** rubric 缺少必要维度、存在重复 key 或阈值超出量表范围
- **THEN** 加载/校验失败并抛出明确错误

### Requirement: 评分表生成、严格合并与汇总
`python -m evals.rubric template --report <slow.json> --output <scores.yaml>` SHALL 为报告中的全部用例生成评分表；`merge` SHALL 严格校验 `report`、`rubric_version`、`rater`、与报告完全一致的 case 集合及每例五个 1–5 分整数分数（可选 notes ≤500 字），全部合法时写入每个 case 的 `human_scores` 并生成 `human_score_summary`（scored/unscored/passed/failed 数、各维度均值、总平均与阈值）；任一缺失、多余、越界、未知 rubric 版本或非整数 MUST 拒绝并不写出结果。

#### Scenario: 全部用例评分后合并成功
- **WHEN** 评分者对报告全部用例提交合法五维分数并执行 merge
- **THEN** 输出报告保留原结果并为每例写入 `human_scores`，`human_score_summary` 统计各维度平均、总平均与按阈值判定的 passed/failed 数

#### Scenario: 不完整或非法评分被拒绝
- **WHEN** 评分表缺少某个用例、某维度为空、分数越界、case 多余或 rubric 版本不匹配
- **THEN** merge 返回非 0/抛出校验错误，不生成部分评分结果

### Requirement: 人工评分与安全评测分离
内容质量 `human_scores` MUST 独立于安全审核与慢跑执行状态：`status=completed` 或 `safety_review=passed` MUST NOT 自动等同内容评分通过；未填写评分的用例 MUST 保持 `human_scores=null` 且不计入 passed/failed，报告不得使用伪造/自动填充的人工分数。

#### Scenario: 未评分报告不被视为通过
- **WHEN** 慢跑报告尚未填写 `human_scores`
- **THEN** `human_score_summary` 的 `scored_cases=0`、`passed_cases=0`、`overall_average=null`，不把执行成功写成内容质量通过
