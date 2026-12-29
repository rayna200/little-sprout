# ADR-0005: 管理端资源库与 `content/` 单一真源边界

- 状态：Accepted
- 日期：2026-12-29

## 背景

P0 管理端最初只有只读运营能力（overview、审计、规则、来源、评测）。实际演示需要管理员维护指南摘录、活动模板与参考资料，因此新增 `resources` 表、资源库 API 与 `/admin/resources` 页面。

必须明确两份数据的关系，避免出现“两套真源”或让未经安全审核的资源绕过生成链路：

- 根目录 `content/` 是生成、检索与确定性安全规则的运行时输入（ADR-0004）。
- 管理员资源库是可编辑、可审核、可归档、可导入导出的运营资料库。

同时必须保留既有只读保护边界：安全规则文件、审计日志、已确认活动、家长反馈、账号/班级数据不能被资源库接口修改。

## 决定

1. **单一真源边界**
   - 生成/检索/安全规则的运行时真源仍是 `content/`；本变更不修改生成链路。
   - SQLite `resources` 表是管理端资源库的唯一真源；资源增删改查、审核、归档、导入导出只读写 `resources`（及 `audit_logs`）。
   - `resources` 与 `content/` 之间不做自动复制、同步、双写或迁移；不从 `content/` 导入初始资源，也不让 `resources` 覆盖 `content/`。
   - 资源库先只做管理端存储，**不接入生成检索**。未来若接入，须另立 ADR/变更明确唯一真源与迁移策略。
2. **受控资源库 CRUD（仅管理员）**
   - 新增第 10 张 P0 表 `resources`（`org_id`、`category`、`title`、`summary`、`body`、`url`、`age_band`、`theme`、`tags_json`、`source_note`、`status`、`version`、审计列与 `archived_at`）。
   - 类别仅 `guideline_excerpt`、`activity_template`、`reference`（文本/链接）；状态机 `draft → reviewed → archived`，`archived` 不可编辑/审核；每次 PATCH 递增 `version` 并重置为 `draft`；不提供物理删除或取消归档。
   - 8 个端点全部在 `/api/admin/resources`，读接口 `require_admin`，写接口经 gateway `admin_write_rate_limit`；错误码与统一 envelope 由 `backend/app/gateway/` 提供（新增 `RESOURCE_NOT_FOUND` 404、`RESOURCE_IMMUTABLE` 409）。
   - 所有写操作写 `audit_logs`（`resource.create/update/review/archive/import`），元数据不含正文；只读与导出不写审计；支持搜索/筛选/分页、JSON 导出与全量校验事务式导入（≤100 项）。
3. **只读保护范围不变**
   - `content/safety_rules.yaml`、`content/` 文件、`audit_logs`、已确认/归档活动、家长反馈、账号/班级均不因资源库开放写入；既有 `/api/admin/*` 只读端点契约不变。
4. **前端复用现有工程**
   - 不新建第二套前端脚手架，也不做纯静态页；复用 `frontend/`（React 18 + Vite + TS + Ant Design 5）。
   - 仅新增管理员保护的 `/admin/resources` 页面与 `/admin` 入口按钮；教师端、家长端页面不改动。

## 后果

- 优点：管理资料与生成输入职责清晰，不会因管理员编辑资源而改变线上生成/安全审核行为；只读保护边界可测试、可审计。
- 约束：管理员在资源库中的修改不会自动影响活动生成；接入生成前必须先解决真源归属。资源库目前不提供删除/恢复，归档即退出日常列表。
- 后续：如资源量增长或需要生成引用，另立 ADR/OpenSpec 变更评估真源迁移、导入发布流程与检索接入。
