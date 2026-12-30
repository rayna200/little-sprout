# Eval Reports

评测输出报告目录（P0 使用文件报告，不入库）。

- `fast-<timestamp>.json`：快跑层确定性安全/年龄/内容/Schema 评测（无 LLM）
- `slow-<timestamp>.json`：慢跑层模型生成样例与红队样例记录，包含完整候选内容、`rubric_version` 与 `human_score_summary`（人工 rubric 评分字段 `human_scores` 默认为 `null`；使用 `python -m evals.rubric template/merge` 评分汇总，见 `evals/scores/README.md`）
- 管理员只读接口 `GET /api/admin/eval-runs` 按文件名倒序返回最多 20 条合法报告，损坏/非报告 JSON 会被跳过
- 报告可能包含评测用例输入与候选摘要，不包含 system prompt、API key、密钥或家长 token
