# Design

## Context

`scripts.demo_flow` 是演示 runbook 的一键验证入口，当前顺序验证 health、教师完整闭环、班级汇总、管理员 overview/eval-runs。管理端资源库已实现并有独立 pytest，但演示脚本未覆盖；`docs/Resume-Demo-v0.1.md` 也没有可复用的浏览器截图。

## Decisions

### 1. 演示脚本资源库步骤

在 `admin_eval_runs` 后追加以下步骤，全部使用管理员 JWT：

1. `POST /api/admin/resources`：创建 `reference` 资源（title 含本次 `activity_id` 保证唯一；body/url/source_note 为演示值），断言 `status=draft`、`version=1`。
2. `PATCH /api/admin/resources/{id}`：修改 `summary`，断言 `status=draft`、`version=2`。
3. `POST /api/admin/resources/{id}/review`：断言 `status=reviewed`。
4. `GET /api/admin/resources/export`：断言导出 JSON 中能找到刚创建的 `title`，且条目不含 `id`/`org_id` 等内部字段。
5. `POST /api/admin/resources/{id}/archive`：断言 `status=archived`、`archived_at` 非空。

摘要新增 `resource_id`、`resource_status`、`resource_version`，步骤名依次为 `admin_resource_create`、`admin_resource_update`、`admin_resource_review`、`admin_resource_export`、`admin_resource_archive`。不输出资源正文、密码、JWT、家长 token。每次演示会留下一条归档资源；默认列表/导出排除归档，不污染演示视图，无需额外清理接口。

### 2. 浏览器 E2E 与截图

- 对运行中的本地 mock 服务（`http://127.0.0.1:8000`）使用浏览器自动化执行：
  - 管理员登录 → `/admin` → `/admin/resources`：验证入口、只读提示、创建/编辑/审核/归档、搜索与导出触发；
  - 教师登录 → `/teacher/activities`：触发 mock 生成并查看候选；
  - 教师活动详情/班级汇总：通过 API 或 UI 准备已确认活动与家长任务，验证页面展示；
  - 家长页 `/p/:token`：验证匿名展示与反馈提交（可用 API 创建 token 后浏览器打开）。
- 截图存入 `docs/screenshots/`（文件命名 `01-login.png` 等），仅包含演示数据；不截取密码、JWT、完整提示词或真实儿童信息。
- 在 `docs/Resume-Demo-v0.1.md` §7 引用截图并记录 E2E 实际验证范围；未覆盖的手动检查项仍需如实说明。

### 3. 文档状态同步

仅更新 `docs/PRD-v0.2.md` 头部状态/日期说明，不改产品契约；同步 README/ACCEPTANCE_MAP 中的演示脚本步骤数量与已验证事实。

## Risks / Trade-offs

- 浏览器 E2E 依赖本机 Chromium 运行时与已启动服务；若浏览器不可用则如实记录并在文档保留未验证声明，不伪造截图。
- 截图可能随 UI 改动过期；作为文档证据随版本管理，后续 UI 变更需同步更新。
- 演示脚本重复执行会在本地 SQLite 累积归档资源；可接受，`python -m app.seed --reset` 可清空。
