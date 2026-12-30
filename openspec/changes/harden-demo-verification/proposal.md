# Proposal

## Why

P0 功能已完成，但演示验证仍有两个缺口：`scripts.demo_flow` 只覆盖到管理员 overview/eval-runs，未覆盖新增资源库；浏览器侧尚无自动化 E2E 记录与可引用的截图证据，`docs/Resume-Demo-v0.1.md` 仍写着“未做浏览器自动化 E2E/截图”。此外 PRD 头部状态仍写“尚未开始业务代码”，与实际交付状态不一致。

## What Changes

- 扩展 `backend/scripts/demo_flow.py`：在管理员检查后新增资源库流程（创建 draft v1 → 编辑 version 2/draft → 审核 reviewed → 导出确认包含 → 归档 archived），输出仅含资源 ID/状态/版本等摘要，不输出正文、密码、JWT 或家长 token；保留原 13 步与全部既有摘要字段。
- 新增自动化测试/验证：运行 `python -m scripts.demo_flow` 与后端全量 pytest，确认脚本流程通过且原行为不变。
- 使用真实浏览器执行关键页面 E2E（登录、教师活动、管理只读页、资源库、家长页），将脱敏截图存入 `docs/screenshots/`，并在 `docs/Resume-Demo-v0.1.md` 中引用与记录已验证事实。
- 同步文档：更新 `docs/PRD-v0.2.md` 头部状态为 P0 实现同步；更新 `docs/Resume-Demo-v0.1.md` 演示步骤、已验证事实、截图与未验证边界；更新 `backend/tests/ACCEPTANCE_MAP.md`、`backend/README.md` 的脚本步骤说明。

**不在本变更范围：** 新增产品功能、修改既有 API/数据模型/安全规则、真实 DeepSeek 联网探针、Docker 实际构建、慢跑层人工评分、资源库接入生成检索。

## Capabilities

### Modified Capabilities

- `demo-runbook-resume`: 修改“端到端演示脚本”要求以覆盖管理员资源库检查；新增“演示截图与浏览器 E2E 证据”要求。

## Impact

- 脚本：`backend/scripts/demo_flow.py`。
- 文档与截图：`docs/PRD-v0.2.md`、`docs/Resume-Demo-v0.1.md`、`docs/screenshots/*.png`、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`。
- 不修改后端业务代码、前端业务代码、数据库结构与 `content/`。
