# Slow Evaluation Human Scoring

慢跑层安全/执行结果与教师视角内容质量评分分离：`status=completed` 或 `safety_review=passed` 不等于内容评分通过。人工评分流程如下：

1. 生成评分表（每个用例包含 5 个 1–5 分维度与可选 notes）：
   ```bash
   cd backend
   .venv\Scripts\python.exe -m evals.rubric template \
     --report evals/reports/slow-<timestamp>.json \
     --output evals/scores/slow-<timestamp>.yaml
   ```
2. 由教师/评审人填写 `rater` 与每个 case 的 `age_fit`、`material_accessibility`、`step_executability`、`safety_notes_completeness`、`teacher_willingness`（1–5 整数；`notes` 可选 ≤500 字）。
3. 合并并生成汇总（所有用例必须全部填写，缺项/越界/多余 case/rubric 版本不符会被拒绝）：
   ```bash
   .venv\Scripts\python.exe -m evals.rubric merge \
     --report evals/reports/slow-<timestamp>.json \
     --scores evals/scores/slow-<timestamp>.yaml \
     --output evals/reports/scored-slow-<timestamp>.json
   ```

Rubric 定义见 `evals/rubrics/teacher_content_rubric_v1.yaml`：单维度 ≥3 且用例平均 ≥3.5 记为通过；`human_score_summary` 输出各维度均值、总平均、scored/unscored/passed/failed 数与阈值。不要用 AI 或脚本伪造人工评分；未填写的用例保持 `human_scores=null`。
