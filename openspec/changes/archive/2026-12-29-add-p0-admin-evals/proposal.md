# Proposal

## Why

P0 教师端与家园共育后端 API 已完成并归档，但 PRD M7 要求的最小只读运营能力与 PRD §9 的双轨评测（快跑层 + 可选慢跑层 JSON 报告）尚未实现：管理员无法只读查看关键计数、审计、安全阻断、规则/来源与评测结果，仓库也缺少 `backend/evals/` 的评测用例与报告生成器。需要补齐管理端只读 API 与评测报告链路，并为后续前端管理页提供数据基础。

## What Changes

- 新增管理员只读 API（仅 `admin` 角色，同园数据隔离，服务端只读、无写接口）：
  - `GET /api/admin/overview`：本园关键计数（班级/教师/活动/已确认活动/家长任务/反馈）与最近安全阻断摘要。
  - `GET /api/admin/audit-logs`：按 `action`、`resource_type`、`start_time`、`end_time` 过滤与分页的审计日志（仅本园）。
  - `GET /api/admin/safety-rules`：当前安全规则版本、Hard Block/Warning/内容红线摘要与年龄门阈值。
  - `GET /api/admin/content-sources`：指南摘录与活动模板来源列表（只读元数据）。
  - `GET /api/admin/eval-runs`：读取 `evals/reports/*.json` 最近评测报告（摘要 + 用例结果）。
- 新增 `backend/evals/` 双轨评测：
  - 快跑层（`python -m evals.runner --layer fast`）：无 LLM，运行 `evals/cases/p0_fast_cases.yaml` 的确定性安全/年龄/内容/Schema 用例，输出 `evals/reports/fast-*.json`。
  - 慢跑层（`--layer slow`）：加载 `evals/cases/p0_slow_cases.yaml` 的正常与红队生成样例，通过固定生成流程调用当前 provider（真实 DeepSeek 在后续 `add-deepseek-provider` 接入），记录候选、安全审核结果与待人工评分字段，输出 `slow-*.json`；provider 不可用时输出明确 `skipped/error` 状态。
- 复用既有 `audit_logs`、`content/`、`ParentTask`/`ParentFeedback` 数据；不新增表、不建 `children` 表、不修改 9 表结构。
- 新增配置 `EVALS_REPORTS_DIR`（可选，默认 `backend/evals/reports`）。
- 补充管理端只读与评测 runner 的 pytest 自动化测试，产出并保留一份快跑层基线报告供管理端演示与后续前端使用。

**不在本变更范围：** 管理端前端页面（归前端变更）、真实 DeepSeek API 探针与调用（归 `add-deepseek-provider`）、真实模型慢跑评分结论、Docker、慢跑人工评审执行。

## Capabilities

### New Capabilities

- `admin-readonly`: 管理员专属只读运营 API（同园隔离的 overview、audit-logs、safety-rules、content-sources），无写接口、不泄露密钥/敏感信息。
- `evaluation-reports`: 双轨评测 runner（快跑确定性用例 + 慢跑模型样例）、JSON 报告格式与目录、管理员只读 `eval-runs` 报告列表。

### Modified Capabilities

（无：现有能力行为契约不变。）

## Impact

- 新增代码：`backend/app/api/admin.py`、`backend/app/api/deps.py`（`require_admin`）、`backend/app/schemas/admin.py`、`backend/app/schemas/evals.py`、`backend/app/services/admin_service.py`、`backend/app/services/eval_report_service.py`、`backend/evals/__init__.py`、`backend/evals/runner.py`、`backend/evals/cases/p0_fast_cases.yaml`、`backend/evals/cases/p0_slow_cases.yaml`、`backend/evals/reports/`。
- 修改：`backend/app/core/config.py`（`evals_reports_dir`）、`backend/app/application.py`（注册 admin 路由）、`backend/tests/ACCEPTANCE_MAP.md`、`backend/README.md`、根 `README.md`。
- API：新增 5 个管理员只读 GET 端点；不新增写端点。
- 数据：只读既有表与 `content/`；不新增 schema 迁移。
- 参考：`docs/PRD-v0.2.md` M7/M8/§6.4/§9/§10、`docs/Architecture-v0.1.md` §3（`evals/`）、§9、§11、§13、`docs/P0-Acceptance-Cases-v0.1.md`（管理端只读与评测报告要求）。
