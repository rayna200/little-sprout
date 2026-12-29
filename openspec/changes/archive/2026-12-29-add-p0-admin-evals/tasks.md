# Tasks

## 1. 管理端只读 API

- [x] 1.1 在 `api/deps.py` 增加 `require_admin`，新增 `app/schemas/admin.py` 与 `app/services/admin_service.py`，实现 `GET /api/admin/overview`（本园计数 + 最近 10 条 `safety.blocked` 摘要）与权限/组织隔离；验证：测试覆盖未认证 401、教师 403、管理员 200、计数与跨园隔离
- [x] 1.2 实现 `GET /api/admin/audit-logs`（action/resource_type/start_time/end_time 过滤、分页、本园隔离、metadata 解析、非法参数 400）；验证：接口测试覆盖过滤、时间区间、排序分页、非法参数与跨园隔离
- [x] 1.3 实现 `GET /api/admin/safety-rules` 与 `GET /api/admin/content-sources` 只读摘要（规则版本/12 HB/6 warning/内容红线/年龄门；12 模板来源 + 5 指南来源元数据），并注册 admin 路由；验证：接口测试覆盖权限、数量、字段与摘要内容，无密钥/敏感字段

## 2. 双轨评测 runner 与用例

- [x] 2.1 在 `Settings` 增加 `evals_reports_dir`（环境变量 `EVALS_REPORTS_DIR`，默认 `backend/evals/reports`，空值回退）并补配置测试；创建 `backend/evals/` 包、`evals/cases/p0_fast_cases.yaml`（SEC-01~20 + FUNC-01~06 共 26 条确定性用例）与 `evals/reports/README.md`；验证：配置测试通过，用例文件可被加载且数量/ID 完整
- [x] 2.2 实现 `evals/runner.py` 的快跑层：加载用例、构造基础活动、调用确定性 Schema/安全审核、比较期望、生成 `fast-*.json` 报告与 CLI 退出码；验证：单测/CLI 测试覆盖全部 26 用例通过生成 passed 报告，以及期望不符时 status=failed 且退出非 0
- [x] 2.3 实现慢跑层：`evals/cases/p0_slow_cases.yaml`（10 正常 + 10 红队）、基于固定生成流程 + 可注入 provider 运行、记录候选/安全审核/`human_scores=null`、生成 `slow-*.json`，处理 `completed`/`skipped`/`error` 状态且不写 system prompt/密钥；验证：使用 mock provider 与故障 provider 的测试覆盖报告结构、状态与脱敏
- [x] 2.4 运行 `python -m evals.runner --layer fast` 生成快跑基线报告并保留在 `backend/evals/reports/`；验证：报告文件命名/字段符合规范且 status=passed、summary.failed=0

## 3. 管理端评测报告读取

- [x] 3.1 实现 `services/eval_report_service.py` 与 `GET /api/admin/eval-runs`：读取报告目录 `*.json`，按文件名倒序最多 20 条，跳过损坏/不符合格式文件，目录不存在返回空列表，仅管理员访问且不返回服务器路径；验证：接口测试覆盖排序/上限/损坏跳过/空目录/权限

## 4. 测试、文档与归档准备

- [x] 4.1 新增 `tests/test_admin.py` 与 `tests/test_evals.py` 并核对验收覆盖（管理员只读边界、跨园隔离、审计过滤分页、规则/来源摘要、快跑/慢跑 runner、报告读取）；运行完整 `backend` pytest（既有 127 + 新增用例）确保全绿；验证：`pytest -q` 全部通过，记录新总数
- [x] 4.2 更新 `backend/README.md`（管理端只读 API、evals runner 命令与报告目录）与 `backend/tests/ACCEPTANCE_MAP.md`（新增管理端/评测覆盖项、未覆盖项仍为真实 DeepSeek/前端/Docker）；验证：文档命令与实际 CLI/接口一致
- [x] 4.3 更新根 `README.md` 当前阶段与测试数；验证：无过期阶段描述

## Workflow follow-up

- 实现、评审与验收完成后，按 OpenSpec archive 流程归档本变更并把 `admin-readonly`/`evaluation-reports` delta specs 同步到 `openspec/specs/`。
- 归档后按既定顺序继续：前端三端 → 真实 DeepSeek provider → Docker/演示/简历材料。
