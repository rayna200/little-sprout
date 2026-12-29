# Tasks

## 1. 新建 gateway 包（逐模块搬运，不改逻辑）

- [x] 1.1 创建 `backend/app/gateway/errors.py`：迁入 `ERROR_STATUS_CODES`、`AppError`，新增 `error_envelope()` helper（与当前 `application._error_envelope` 结构逐字段一致）；验证：模块可导入且单元检查错误 envelope 键/值一致
- [x] 1.2 创建 `backend/app/gateway/logging.py`：迁入 `setup_logging()`、`redact_log_path()` 与请求日志 helper（logger 名保持 `littlesprout`，禁用 `uvicorn.access`，路径正则一致）；验证：导入与 `redact_log_path` 原断言一致
- [x] 1.3 创建 `backend/app/gateway/rate_limit.py`：逐类迁入 `LoginRateLimiter`、`GenerationRateLimiter`、`ParentRateLimiter`（逻辑/字段/锁不变）；验证：导入成功，相关限流测试后续通过
- [x] 1.4 创建 `backend/app/gateway/middleware.py`（`register_request_middleware(app, settings)`）与 `gateway/handlers.py`（`register_exception_handlers(app)`）：从 `application.py` 原样迁移 request_id/体积限制/日志/异常兜底与 4 个异常处理器；验证：错误 envelope、request_id 头/体、413/500 分支与现有逻辑一致
- [x] 1.5 创建 `backend/app/gateway/deps.py`（迁入 `get_settings/get_content_pack/get_db/get_current_user/require_teacher/require_teacher_or_admin/require_admin`）、`gateway/setup.py`（`setup_gateway(app, settings)` 初始化日志/三个 limiter/middleware/handlers）与 `gateway/__init__.py`（导出公共入口，无副作用）；验证：模块可导入且 `setup_gateway` 注册全部网关职责

## 2. 应用工厂瘦身与全仓导入更新

- [x] 2.1 精简 `backend/app/application.py`：仅保留 `create_app` 装配（配置/engine/session/content/provider/graph、state、`setup_gateway`、路由注册、前端静态托管/SPA fallback）；移除内联 logger/`_redact_log_path`/`_setup_logging`/`_error_envelope`/middleware/exception handlers/limiter 导入；SPA `/api` 未知路径错误改用 `gateway.errors.error_envelope`；验证：`create_app` 可导入/实例化，行为与重构前一致
- [x] 2.2 更新所有路由导入：`app/api/{activities,admin,auth,classes,health,parent,parent_tasks}.py` 改为从 `app.gateway.deps` 导入依赖、`AppError` 从 `app.gateway.errors` 导入；验证：全仓 grep 无 `app.api.deps` 引用
- [x] 2.3 更新其余导入：`core/security.py`、`agent/graph.py`、`services/{activity_service,admin_service,class_overview_service,parent_task_service}.py`、`evals/runner.py` 的 `AppError` 改从 `app.gateway.errors`；`tests/test_parent_unit.py` 将 `_redact_log_path` 导入改为 `app.gateway.logging.redact_log_path`；验证：全仓 grep 无 `app.core.errors` / `app.services.rate_limit` 引用
- [x] 2.4 删除旧文件 `backend/app/api/deps.py`、`backend/app/core/errors.py`、`backend/app/services/rate_limit.py`，确认无残留导入或重复定义；验证：`python -c "import app.application"` 成功且旧模块不存在（find_spec None）

## 3. 行为回归与结构校验测试

- [x] 3.1 运行完整 `backend` pytest（既有 154 用例全部保持行为断言不变 + 如有新增结构测试）并确认全绿；验证：`pytest -q` 通过，记录通过数
- [x] 3.2 新增/运行网关结构校验（建议 `tests/test_gateway_structure.py`）：gateway 入口可导入、application.py 不再定义 middleware/exception_handler/limiter、旧模块已移除、`create_app` 注册三个 limiter、错误 envelope 与 helper 一致；验证：测试通过
- [x] 3.3 启动 uvicorn 做重构后 HTTP 冒烟：`/api/health`、未登录 `/api/activities`（401 envelope + `X-Request-Id`）、登录、生成 3 候选、家长无效 token 404、非法请求体 413、未知 `/api` 路径 JSON 错误、SPA 路由 index 返回；并核对结构化日志不含密码/JWT/家长 token；验证：各响应状态/结构/头与重构前一致

## 4. 文档对齐

- [x] 4.1 更新 `docs/Architecture-v0.1.md`：§3 目录树加入 `app/gateway/`（列出 7 个模块）、移除 `core/errors.py` 与 `services/rate_limit.py` 归属说明、`main.py`/`application.py` 注释调整；§2 总体结构注明网关层由 `gateway/` 承载；§5 增加显式网关层模块职责说明；验证：文档列出的文件与实际目录一致
- [x] 4.2 更新 `backend/README.md`：新增“网关层（`backend/app/gateway/`）”说明（错误/日志/中间件/异常处理器/鉴权依赖/限流/装配与依赖方向），说明 `application.py` 仅应用装配；验证：文档命令/路径与实际一致

## 5. 收尾

- [x] 5.1 检查 `git diff` 仅包含网关归属迁移、导入路径、结构测试与文档更新，无业务逻辑/API/依赖变化；验证：`git status` 与 diff 审阅通过
- [x] 5.2 全量回归 `pytest -q` 再次通过并提交重构，按 OpenSpec archive 流程归档本变更（`skip_specs: true`，无 delta spec）；验证：工作区干净、归档完成

## Workflow follow-up

- 实现、评审与验证完成后，按 OpenSpec archive 流程归档 `refactor-gateway-layering`（无 specs delta；保留 `skip_specs: true`）。
- 归档后按需继续之前讨论的前端展示优化与后台资源库变更。
