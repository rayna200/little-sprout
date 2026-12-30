# Tasks

## 1. 演示脚本资源库步骤

- [x] 1.1 扩展 `backend/scripts/demo_flow.py`：在管理员 eval-runs 后追加资源库 create → patch → review → export → archive 五步与摘要字段；验证：源码检查输出不含密码/JWT/token/正文，既有 13 步与摘要字段保留
- [x] 1.2 对运行中的本地 mock 服务执行 `python -m scripts.demo_flow --base-url http://127.0.0.1:8000`；验证：退出码 0、18 个步骤全部成功、摘要含 `resource_id/status/version` 且无敏感信息

## 2. 浏览器 E2E 与截图

- [x] 2.1 用浏览器自动化完成管理员登录 → `/admin` → `/admin/resources` 的入口、只读提示、新建/编辑/审核/归档、搜索/导出检查；验证：页面可见状态与接口结果一致
- [x] 2.2 用浏览器自动化完成教师 `/teacher/activities` 生成候选与活动/班级页面检查，以及家长 `/p/:token` 匿名页面检查；验证：关键区块可见、无控制台阻断错误
- [x] 2.3 保存脱敏截图到 `docs/screenshots/` 并在 `docs/Resume-Demo-v0.1.md` §7 引用；验证：截图存在、仅演示数据、无敏感信息

## 3. 文档收尾与归档

- [x] 3.1 更新 `docs/PRD-v0.2.md` 头部状态、`docs/Resume-Demo-v0.1.md`（验证事实/脚本步骤/截图/未验证边界）、`backend/README.md` 与 `backend/tests/ACCEPTANCE_MAP.md`；验证：文档与脚本/截图/测试结果一致
- [x] 3.2 运行后端全量 pytest、前端构建与冒烟，检查 `git diff` 仅涉及脚本/文档/截图/OpenSpec，提交实现与文档同一次提交，按 OpenSpec archive 流程归档并验证 `openspec validate --specs` 通过、无活跃变更
