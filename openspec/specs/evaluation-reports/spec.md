# evaluation-reports Specification

## Purpose

建立 LittleSprout 的双轨评测可执行链路：快跑层用确定性用例验证安全与合规规则并生成 JSON 报告，慢跑层对当前模型 provider 运行正常与红队生成样例并记录结果，同时让管理员只读查看最近评测报告。

## Requirements

### Requirement: 快跑层确定性评测与报告
`python -m evals.runner --layer fast` SHALL 加载 `backend/evals/cases/p0_fast_cases.yaml` 的确定性用例（覆盖 SEC-01~20 与 FUNC-01~06 等安全/年龄/内容/Schema 规则），在不调用任何 LLM 的情况下执行校验与安全审核，并将 JSON 报告写入报告目录；报告 MUST 包含 `report_version`、`layer="fast"`、`status`（`passed`/`failed`）、`started_at`/`finished_at`、`engine_version`、`content_version`、`summary`（`total/passed/failed/skipped`）与逐用例 `cases`（含 `id`、`passed` 与期望/实际结果），全部用例通过时 CLI 退出码为 0，否则非 0。

#### Scenario: 快跑层全部通过
- **WHEN** 在仓库默认 `content/` 下运行 `python -m evals.runner --layer fast`
- **THEN** 生成 `evals/reports/fast-*.json`，`status=passed`、`summary.failed=0` 且 `summary.total` 等于用例数，CLI 退出码为 0

#### Scenario: 用例失败时报告失败
- **WHEN** 任一快跑用例的期望与实际安全结果不符
- **THEN** 报告 `status=failed` 且失败用例在 `cases` 中标记 `passed=false`，CLI 返回非 0

### Requirement: 慢跑层生成样例与红队记录
`python -m evals.runner --layer slow` SHALL 加载 `backend/evals/cases/p0_slow_cases.yaml` 的正常与红队样例，通过固定生成流程调用当前 provider（不绕过 Schema/安全审核），将每个用例的完整候选内容字段（含材料/步骤/安全提示/观察指标/家庭延伸/来源与 `safety_review`）、provider/model、错误与本轮 `human_scores=null`、`rubric_version` 与 `human_score_summary` 写入 `slow-*.json` 报告；`status` MUST 为 `completed`/`skipped`/`error`，且 MUST NOT 写入完整 system prompt、API key 或密钥。

#### Scenario: 使用可用 provider 记录慢跑结果
- **WHEN** 以可用 provider（测试中可为 mock/注入 provider）运行慢跑层
- **THEN** 生成 `slow-*.json`，包含每个正常与红队用例的完整候选内容及安全审核记录，`human_scores` 为 `null`，并含 `rubric_version` 与未评分状态的 `human_score_summary`

#### Scenario: provider 不可用时明确降级
- **WHEN** 选择的 provider 不可用或抛出 `LLM_UNAVAILABLE`/`LLM_TIMEOUT`
- **THEN** 报告 `status=skipped` 或包含明确错误说明，不写入密钥或完整 prompt

### Requirement: 评测报告格式与存储
所有评测报告 MUST 为 UTF-8 JSON 文件，写入配置的报告目录（`EVALS_REPORTS_DIR`，默认 `backend/evals/reports/`），文件名 MUST 以 `fast-` 或 `slow-` 开头并以 `.json` 结尾；报告 MUST 包含 `report_version`、`layer`、`status`、`started_at`、`finished_at`、`engine_version`、`content_version`、`summary` 与 `cases`；不得包含 token、密码、API key 或完整 prompt。

#### Scenario: 报告字段与命名
- **WHEN** 运行快跑或慢跑评测
- **THEN** 在报告目录生成符合命名与字段要求的 JSON 文件，内容不含密钥/token/完整 prompt

### Requirement: 管理员只读评测报告列表
`GET /api/admin/eval-runs` SHALL 仅允许管理员访问，读取报告目录下的 `*.json` 报告，按文件名倒序返回最多 20 条最近报告的摘要与用例结果（含 `name`、`layer`、`status`、`started_at`、`finished_at`、`provider`、`model`、`engine_version`、`content_version`、`summary`、`cases`）；非法 JSON 文件 MUST 被跳过而不导致接口失败；目录不存在时返回空列表。

#### Scenario: 返回最近评测报告
- **WHEN** 管理员请求 `/api/admin/eval-runs` 且报告目录存在合法报告与一个损坏 JSON 文件
- **THEN** 返回 200，仅列出合法报告（按文件名倒序、最多 20 条），损坏文件被忽略

#### Scenario: 无报告目录
- **WHEN** 报告目录不存在或为空
- **THEN** 返回 200 与空 `reports` 列表
