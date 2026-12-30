# Spec Delta

## MODIFIED Requirements

### Requirement: 慢跑层生成样例与红队记录
`python -m evals.runner --layer slow` SHALL 加载 `backend/evals/cases/p0_slow_cases.yaml` 的正常与红队样例，通过固定生成流程调用当前 provider（不绕过 Schema/安全审核），将每个用例的完整候选内容字段（含材料/步骤/安全提示/观察指标/家庭延伸/来源与 `safety_review`）、provider/model、错误与本轮 `human_scores=null`、`rubric_version` 与 `human_score_summary` 写入 `slow-*.json` 报告；`status` MUST 为 `completed`/`skipped`/`error`，且 MUST NOT 写入完整 system prompt、API key 或密钥。

#### Scenario: 使用可用 provider 记录慢跑结果
- **WHEN** 以可用 provider（测试中可为 mock/注入 provider）运行慢跑层
- **THEN** 生成 `slow-*.json`，包含每个正常与红队用例的完整候选内容及安全审核记录，`human_scores` 为 `null`，并含 `rubric_version` 与未评分状态的 `human_score_summary`

#### Scenario: provider 不可用时明确降级
- **WHEN** 选择的 provider 不可用或抛出 `LLM_UNAVAILABLE`/`LLM_TIMEOUT`
- **THEN** 报告 `status=skipped` 或包含明确错误说明，不写入密钥或完整 prompt
