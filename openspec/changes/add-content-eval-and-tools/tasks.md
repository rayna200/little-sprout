# Tasks

## 1. 受控工具层

- [x] 1.1 新增 `backend/app/agent/tools.py`（`ToolRegistry`、5 个白名单工具、`ToolError`、调用痕迹记录）；在 `app/agent/graph.py` 接入工具并在 `meta.tool_calls` 输出名称/状态/耗时摘要，保持候选/错误行为等价；验证：现有生成/安全/评测测试不回归
- [x] 1.2 新增 `backend/tests/test_agent_tools.py` 覆盖工具注册/白名单/返回值、固定流程调用顺序与 `meta.tool_calls`、无 prompt/参数泄露、未知工具拒绝；验证：新增测试通过

## 2. 内容质量评测工作流

- [x] 2.1 新增 `backend/evals/rubrics/teacher_content_rubric_v1.yaml` 与 `backend/evals/rubric.py`（rubric 加载/校验、模板生成、严格评分校验、merge 写入 `human_scores` 与 `human_score_summary`、CLI `template`/`merge`）；验证：rubric/CLI 单测通过
- [x] 2.2 扩展 `backend/evals/runner.py` 慢跑报告记录完整候选内容字段、`rubric_version` 与 `human_score_summary`；更新现有慢跑测试断言；验证：mock/真实 provider 报告结构正确且不含 prompt/API key
- [x] 2.3 新增 `backend/tests/test_content_evaluation.py` 覆盖模板/完整评分 merge/缺项越界未知版本拒绝/阈值通过失败/CLI；验证：新增测试全部通过

## 3. 验证、文档与归档

- [x] 3.1 运行后端全量 pytest；用真实 DeepSeek 执行一次工具化生成验证 `meta.tool_calls` 与 3 候选 passed；如执行真实慢跑报告则记录新报告与 rubric 元数据
- [x] 3.2 更新 `docs/PRD-v0.2.md` §9 内容 rubric、`docs/Architecture-v0.1.md`（工具层/评测/目录）、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、`docs/Resume-Demo-v0.1.md`、`docs/Resume.md`；新增 `backend/evals/scores/README.md` 评分说明
- [x] 3.3 检查 `git diff`，提交实现与文档同一次提交，同步 specs 并归档 `add-content-eval-and-tools`，推送 GitHub，验证 `openspec validate --specs` 通过且无活跃变更
