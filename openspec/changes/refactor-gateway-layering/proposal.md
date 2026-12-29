# Proposal

## Why

当前后端虽然已经实现网关职责（request_id、请求体限制、结构化日志、统一错误/异常处理、限流、鉴权依赖），但代码分散在 `application.py`、`core/errors.py`、`api/deps.py`、`services/rate_limit.py` 中，边界不清晰，不像 ChemAI 那样有显式的网关层。需要一次**纯重构**把网关职责集中到 `backend/app/gateway/`，让目录结构与架构文档对齐，同时保证所有 API 行为、错误格式、request_id、限流、审计完全不变。

## What Changes

- 新建 `backend/app/gateway/` 显式网关包，按职责拆分：
  - `errors.py`：`AppError`、`ERROR_STATUS_CODES`、统一错误响应 `error_envelope()`（从 `core/errors.py` 与 `application.py` 迁入）。
  - `logging.py`：`setup_logging()`、`redact_log_path()`、结构化请求日志构造（从 `application.py` 迁入）。
  - `middleware.py`：`register_request_middleware(app, settings)`，承载 request_id、请求体大小限制、结构化日志与内部异常兜底（从 `application.py` 迁入，逻辑保持不变）。
  - `handlers.py`：`register_exception_handlers(app)`，注册 `AppError` / `RequestValidationError` / `StarletteHTTPException` / 未捕获异常处理器（从 `application.py` 迁入，格式/状态码/错误码保持不变）。
  - `deps.py`：`get_settings`、`get_content_pack`、`get_db`、`get_current_user`、`require_teacher`、`require_teacher_or_admin`、`require_admin`（从 `api/deps.py` 迁入）。
  - `rate_limit.py`：`LoginRateLimiter`、`GenerationRateLimiter`、`ParentRateLimiter`（从 `services/rate_limit.py` 迁入）。
  - `setup.py`：`setup_gateway(app, settings)` 统一初始化日志、限流器状态、中间件与异常处理器；`__init__.py` 导出入口。
- 精简 `backend/app/application.py`：只保留 `create_app` 工厂（配置加载、数据库/内容/provider/生成图初始化、`setup_gateway`、注册路由、前端静态托管与 SPA fallback）；不再内联中间件、异常处理器、错误格式、限流器和 `_redact_log_path`。
- 更新导入归属：`api/*` 路由从 `app.gateway.deps` 导入依赖、从 `app.gateway.errors` 导入 `AppError`；`services/`、`core/security.py`、`agent/graph.py`、`evals/runner.py` 更新 `AppError` 导入路径；删除旧 `api/deps.py`、`core/errors.py`、`services/rate_limit.py`（无兼容 shim；仅更新测试中对 `_redact_log_path` 的导入路径为 `app.gateway.logging.redact_log_path`）。
- 更新 `backend/README.md` 与 `docs/Architecture-v0.1.md`（目录树、总体结构、网关章节）使架构图与代码结构一致。
- **不改变任何业务行为/API 契约**：错误响应结构、状态码、错误码、request_id 头/字段、日志字段与脱敏、体积限制 413、异常兜底 500、登录/生成/家长限流、JWT 鉴权与角色/归属校验、审计、静态托管行为全部保持不变。

## Capabilities

### New Capabilities

（无：纯代码归属重构，不改变任何可观察规格行为；本变更在 `.openspec.yaml` 设置 `skip_specs: true`。）

### Modified Capabilities

（无。）

## Impact

- 新增：`backend/app/gateway/__init__.py`、`errors.py`、`logging.py`、`middleware.py`、`handlers.py`、`deps.py`、`rate_limit.py`、`setup.py`。
- 修改：`backend/app/application.py`、`backend/app/core/security.py`、`backend/app/agent/graph.py`、`backend/app/api/*.py`、`backend/app/services/*.py`、`backend/evals/runner.py`、`backend/tests/test_parent_unit.py`、`backend/README.md`、`docs/Architecture-v0.1.md`。
- 删除：`backend/app/api/deps.py`、`backend/app/core/errors.py`、`backend/app/services/rate_limit.py`（内容迁入 `app/gateway/`）。
- 不新增依赖、不改数据库/接口/前端/评测行为；发布门槛：`pytest -q` 154 passed 全绿且手工/接口冒烟行为一致。
