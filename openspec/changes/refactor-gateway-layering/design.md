# Design

## Context

当前后端分层为 `api/routes` → `services` → `models`，`agent` 承载 LangGraph/provider，`core` 承载配置/数据库/安全/错误；但网关职责分散：
- `application.py` 内联 `_setup_logging`、`_redact_log_path`、`_error_envelope`、`request_context_middleware`、4 个 exception handler、限流器状态初始化。
- `core/errors.py` 仅含 `ERROR_STATUS_CODES`/`AppError`。
- `api/deps.py` 含设置/数据库/内容包依赖与 JWT 鉴权/角色依赖。
- `services/rate_limit.py` 含三个限流器。

所有现有测试（154 个）对错误格式、request_id 响应头/体、日志脱敏、请求体 413、异常 500、登录/生成/家长限流、JWT/角色、静态托管 SPA fallback 均有覆盖，可作为重构行为不变的回归护栏。

## Goals / Non-Goals

**Goals:**

- 建立 `backend/app/gateway/` 显式网关包：错误契约、结构化日志、请求中间件、异常处理器、鉴权限定依赖、限流器、统一 `setup_gateway()`。
- `application.py` 只保留应用装配（配置/DB/内容/provider/图、gateway 注册、路由、静态托管）。
- 所有业务模块导入指向新归属；删除旧模块文件，无重复定义/旧实现遗留。
- 保持全部可观察行为不变，`pytest -q` 154 passed 全绿。
- `backend/README.md` 与 `docs/Architecture-v0.1.md` 目录/网关章节与代码一致。

**Non-Goals:**

- 不修改任何路由路径、请求/响应 schema、状态码、错误码、错误消息、`details`、`request_id` 行为、日志字段/格式/脱敏逻辑、限流算法/默认值、鉴权/断言逻辑、审计写入。
- 不改动 `core/security.py` 的哈希/JWT/token 实现、`core/config.py` 配置项、`core/database.py` 连接/会话、`models/`、`schemas/`、`services/` 业务逻辑、`agent/` 编排/provider、前端、eval runner 行为、Docker/部署配置。
- 不引入新依赖/新框架（不引入 FastAPI middleware 库或第三方网关）；不新增兼容 shim 文件（除文档/测试导入路径外删除旧文件）。

## Decisions

### 1. 网关包模块边界（单向依赖，无循环）

```text
backend/app/gateway/
├─ __init__.py        # 导出 setup_gateway、errors、deps 等公共入口（只 re-export，不执行副作用）
├─ errors.py          # ERROR_STATUS_CODES、AppError、error_envelope()（无 app 内依赖）
├─ logging.py         # logger("littlesprout")、setup_logging()、redact_log_path()、build_request_log()
├─ rate_limit.py      # LoginRateLimiter、GenerationRateLimiter、ParentRateLimiter（无 app 内依赖）
├─ middleware.py      # register_request_middleware(app, settings)；依赖 logging/errors/settings
├─ handlers.py        # register_exception_handlers(app)；依赖 errors
├─ deps.py            # get_settings/get_content_pack/get_db/get_current_user/require_*；依赖 errors、core.config/database/security、models.User、services.content.ContentPack
└─ setup.py           # setup_gateway(app, settings)：setup_logging → 初始化三个 limiter 到 app.state → register_request_middleware → register_exception_handlers
```

依赖方向：`gateway.errors`/`gateway.logging`/`gateway.rate_limit` 为叶模块（不导入 `application`、`api`、`services` 除 `gateway.deps` 可导入 `services.content.ContentPack` 类型）；`application` 只依赖 `gateway.setup` 与 `gateway.errors.error_envelope`（用于静态 SPA fallback 的 `/api` 未知路径错误）；`api.*` 依赖 `gateway.deps` 与 `gateway.errors`；`services/*`/`core/security`/`agent/graph`/`evals/runner` 依赖 `gateway.errors`。无循环导入。

### 2. 错误契约与异常处理器保持逐字节等价

- `gateway/errors.py` 原样保留 `ERROR_STATUS_CODES` 字典与 `AppError` 类字段/默认状态码逻辑；新增 `error_envelope(*, request_id, code, message, details=None) -> dict`，内容保持 `{"error": {"code": ..., "message": ..., "details": details or {}}, "request_id": request_id}`（与当前 `_error_envelope` 相同）。
- `gateway/handlers.py` 的 `register_exception_handlers(app)` 原样搬运四个 handler：
  - `AppError` → `exc.status_code`，`error_envelope(... details=exc.details)`，`request.state.error_code = exc.code`
  - `RequestValidationError` → 400，`INVALID_INPUT`，`message="请求参数校验失败"`，`details={"errors":[{"field":..., "message":...}]}`
  - `StarletteHTTPException` → 状态码保持，映射 `{401:AUTH_REQUIRED,403:FORBIDDEN,404:INVALID_INPUT,405:INVALID_INPUT}`，其余 `INVALID_INPUT`
  - `Exception` → 500，`INTERNAL_ERROR`，`message="服务暂时不可用"`
- 使用 `fastapi.RequestValidationError`、`starlette.exceptions.HTTPException`；不改变 handler 注册顺序/覆盖关系。

### 3. 中间件与日志原样搬运

- `gateway/logging.py`：
  - `logger = logging.getLogger("littlesprout")`（保留 logger 名称，caplog 测试依赖）。
  - `setup_logging()`：root 无 handler 时 `basicConfig(level=INFO, format="%(message)s")`；logger 设 INFO；`logging.getLogger("uvicorn.access").disabled = True`。
  - `redact_log_path(path)`：同样的正则 `^(/api/parent/tasks/)([^/]+)(/.*)?$` → `/api/parent/tasks/[redacted]` + 保留后缀。
  - `build_request_log(...)`：保持现有字段集合 `ts/request_id/level/method/path/user_id/role/status/latency_ms/error_code`，JSON `ensure_ascii=False` 输出。
- `gateway/middleware.py` 的 `register_request_middleware(app, settings)` 通过 `@app.middleware("http")` 注册同名闭包逻辑：
  - 取或生成 `X-Request-Id`；初始化 `request.state.request_id/user_id/role/error_code`；计时。
  - `Content-Length` 超限：413 `INVALID_INPUT`/“请求体过大”、`X-Request-Id` 头、日志错误码 `INVALID_INPUT`、立即返回（与现行为一致）。
  - `call_next` 抛未捕获异常：500 `INTERNAL_ERROR`/“服务暂时不可用”统一结构；设置 `state.error_code`；与当前一致。
  - 正常响应设置 `X-Request-Id` 头并记录结构化日志；早返回/异常分支使用同一 helper 输出相同 JSON 字段；token 路径仍使用脱敏后的 path 记录。
- 注意：FastAPI `@app.middleware` 需在应用开始服务前注册；`setup_gateway` 在 `create_app` 中、`include_router` 之前调用（与当前中间件/处理器注册时机等价的最终行为）。

### 4. 鉴权依赖与限流器迁移

- `gateway/deps.py` 逐函数搬运 `api/deps.py` 内容，仅改导入路径（`from app.gateway.errors import AppError`）；保留 `HTTPBearer(auto_error=False)` 实例与函数签名/默认依赖，行为不变。
- `gateway/rate_limit.py` 逐类搬运 `services/rate_limit.py` 三个限流器，不改算法/字段/线程锁。
- `gateway/setup.py` 的 `setup_gateway(app, settings)` 初始化 `app.state.login_limiter`/`generation_limiter`/`parent_rate_limiter` 三个实例（参数与当前 `create_app` 完全一致）；`application.py` 不再导入 limiter 类。

### 5. 应用工厂瘦身

- `application.py` 保留：
  - `create_app(settings=None, provider=None)`：加载 `settings`、`make_engine`/`init_db`/`make_session_factory`、`load_content`、`create_provider`、`build_generation_graph`；设置 `app.state`（settings/engine/session_factory/content_pack/provider/generation_graph）；调用 `setup_gateway(app, settings)`；按原顺序 `include_router` 7 个 router；按原逻辑注册 `/assets` 静态目录与 `/{full_path:path}` SPA fallback（其中 `/api` 未知路径错误响应改用 `app.gateway.errors.error_envelope`，状态码/错误码/文案不变）。
- 不再定义 `logger`/`_SECRET_FIELD_TOKENS`/`_PARENT_TOKEN_PATH_RE`/`_redact_log_path`/`_setup_logging`/`_error_envelope`/任何 `@app.middleware`/`@app.exception_handler`。
- `main.py` 保持 `app = create_app()`。

### 6. 旧文件与导入清理

- 删除 `app/api/deps.py`、`app/core/errors.py`、`app/services/rate_limit.py`（内容已完整迁入 `gateway/`）；全仓 Python 导入更新：
  - `api/activities.py`、`api/admin.py`、`api/auth.py`、`api/classes.py`、`api/health.py`、`api/parent.py`、`api/parent_tasks.py` → `from app.gateway.deps import ...`
  - 所有 `from app.core.errors import AppError`（`core/security.py`、`agent/graph.py`、`api/*.py`、`services/*.py`、`evals/runner.py`）→ `from app.gateway.errors import AppError`
  - `tests/test_parent_unit.py` 中 `_redact_log_path` 导入 → `from app.gateway.logging import redact_log_path`（仅导入路径调整，断言不变）。
- 不保留旧路径 shim（避免双重归属）；使用 `grep -R` 验证无旧导入残留。

### 7. 文档对齐

- `docs/Architecture-v0.1.md`：
  - §3 目录树：`app/` 下新增 `gateway/`（列出 `setup.py`、`middleware.py`、`handlers.py`、`errors.py`、`deps.py`、`rate_limit.py`、`logging.py`）；`core/` 移除 `errors.py`；`api/` 注释注明路由使用 `gateway.deps`；`services/` 移除 `rate_limit.py`（如有列出）；`main.py` 注释改为入口（`application.py` 应用工厂）。
  - §2 总体结构：在“网关/中间件”一行注明由 `app/gateway/` 承载；补充 `application.py` 应用装配职责。
  - §5 网关与请求生命周期：补充“显式网关层 `backend/app/gateway/` 的模块职责表/说明”，与现有中间件流程文本一致。
- `backend/README.md`：新增“网关层（`backend/app/gateway/`）”小节说明各模块归属与依赖方向；说明 `application.py` 只负责应用装配/路由/静态托管；不改变运行/命令章节。

### 8. 测试与验证

- 现有 154 个 pytest 用例必须全部通过且不做行为断言修改（仅可能 1 处导入路径变更）；覆盖范围已包含错误格式/错误码、request_id 响应头/体、413、统一异常、401/403/429、日志脱敏、token 路径脱敏、限流、静态托管。
- 新增轻量结构测试 `tests/test_gateway_structure.py`（可选但推荐，属于验证非行为变更）：
  - `app.gateway` 可导入且暴露 `setup_gateway`、`AppError`、`error_envelope`、`redact_log_path`、`LoginRateLimiter` 等；
  - `application.py` 源码不再包含 `@app.middleware`/`@app.exception_handler`/`class ...RateLimiter` 定义（归属清晰）；
  - 旧模块 `app.api.deps`/`app.core.errors`/`app.services.rate_limit` 不再存在（`importlib.util.find_spec` 为 None）；
  - `create_app(settings)` 仍注册 limiter 实例、中间件与异常处理器，且错误 envelope 格式与 `error_envelope` 一致。
- 实施后运行完整 `pytest -q` 并核对 154+N 全绿；启动 uvicorn 冒烟 `/api/health`、未登录错误 envelope/request_id、登录、生成、家长 token 404/限流/日志脱敏与静态 SPA 路由；对比重构前后行为一致。

## Risks / Trade-offs

- **中间件注册时机变化**：`setup_gateway` 在 `include_router` 前调用（与当前中间件/异常处理器定义在路由注册前一致）；若在 FastAPI 中 middleware 必须在应用启动前添加，create_app 内调用满足。通过全部现有测试（TestClient）与 uvicorn 冒烟验证。
- **导入遗漏/循环**：`gateway.deps` 导入 `services.content.ContentPack` 类型，`services.content` 不导入 gateway，无循环；`gateway.errors`/`rate_limit`/`logging` 为叶模块。实施后用全仓 grep + import 检查 + pytest 覆盖。
- **测试 caplog logger 名称**：统一仍用 `logging.getLogger("littlesprout")`，否则日志脱敏测试失败；作为显式约束。
- **删除旧模块的兼容性**：仓库内（含 tests/scripts/evals）同步更新导入；对外未发布包，P0 无需保留 shim。若未来外部脚本引用旧路径，可在后续版本按需添加兼容转发（本变更不做）。
- **功能回退风险**：本重构无逻辑变化；若测试失败优先恢复原实现再二分定位，不修改行为断言硬凑通过。

## Migration Plan

1. 新建 `backend/app/gateway/` 各模块（先复制实现并保持行为一致），暂保留旧文件使测试可先通过部分导入。
2. 更新 `application.py` 使用 `setup_gateway` / `gateway.errors.error_envelope`；更新路由/服务/agent/core/evals 导入；删除旧文件；更新测试导入。
3. 运行完整 `pytest -q`、`import` 静态检查、grep 无旧模块引用、uvicorn + HTTP 冒烟回归。
4. 更新 `backend/README.md` 与 `docs/Architecture-v0.1.md`；检查 git diff 仅包含归属/导入/文档变化（无业务逻辑改动）；提交并按 OpenSpec archive 流程归档（`skip_specs: true`，无 delta spec）。

回滚：恢复旧文件并撤回导入改动即可（单次重构提交可 revert）；无数据库/API/依赖变化。

## Open Questions

（无：目标结构、边界与兼容性策略已明确；若需要保留旧导入路径兼容 shim，可在 apply 前告知，否则按“删除旧文件、全仓更新导入”执行。）
