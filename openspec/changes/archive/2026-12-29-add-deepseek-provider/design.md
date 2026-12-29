# Design

## Context

`backend/app/agent/provider.py` 已定义 `ProviderResult`/`LLMProvider` 协议与 `MockProvider`；`create_provider` 对 `deepseek` 返回占位 `UnavailableProvider`，`Settings` 已有 `LLM_BASE_URL/LLM_API_KEY/LLM_MODEL/LLM_TIMEOUT_SECONDS` 并在 deepseek 时校验三项非空。生成流程（LangGraph）已实现 Schema 校验、一次修复重试与确定性安全审核，provider 只需负责一次模型调用与错误映射。当前环境无真实 DeepSeek API key（`backend/.env` 中 `LLM_PROVIDER=mock`），因此本变更通过 `httpx.MockTransport` 完整验证请求/响应/错误路径，真实 API 探针待用户填入 key 后运行脚本核对。

## Goals / Non-Goals

**Goals:**

- 用简单、可测试的 `DeepSeekProvider` 实现 OpenAI-compatible chat-completions 调用，支持结构化 JSON 模式、超时与错误映射、代码围栏清理与 repair_errors 透传。
- 新增可选配置 `LLM_MAX_OUTPUT_TOKENS`、`LLM_JSON_MODE` 并输出到 `.env.example`。
- 提供 `backend/scripts/deepseek_probe.py` 探针脚本，输出无密钥的模型/延迟/JSON 可用性/用量摘要。
- 保持 mock 为默认离线 provider、既有安全/业务契约与 141 个测试全部回归通过；新增自动化测试使用内存 mock HTTP transport，不访问真实网络。

**Non-Goals:**

- 不做真实 API key 的联网调用/成本测量（无 key；脚本交付后由用户运行并人工核对 model id/超时/预算）。
- 不引入 openai SDK/langchain-openai 新依赖（避免依赖膨胀与两套调用栈；`httpx` 已在锁定依赖中）。
- 不实现四级容灾/自动切换 mock/多模型路由；P0 失败即明确错误。
- 不改动生成流程节点、安全规则、活动/家长/管理端业务契约。

## Decisions

### 1. 调用栈：复用 `httpx` 直连 OpenAI-compatible 接口

- 已锁定的 `httpx` 足以构造 POST JSON 请求并处理超时/状态码/JSON；不新增 `openai` SDK 依赖。
- 请求 URL：`base_url.rstrip("/") + "/chat/completions"`；headers：`Authorization: Bearer {settings.llm_api_key}`、`Content-Type: application/json`。
- 请求体：`{"model": settings.llm_model, "messages": [{"role":"system","content": system_prompt},{"role":"user","content": json.dumps(user_payload, ensure_ascii=False)}], "temperature": 0.2, "max_tokens": settings.llm_max_output_tokens, "stream": False}`；`LLM_JSON_MODE=true` 时追加 `"response_format": {"type": "json_object"}`。
- `user_payload` 为 `payload` 去掉 `system_prompt` 后的 JSON 对象（包含 `persona/prompt_version/request/grounding/age_rules/repair_errors`）；`notes` 始终作为 JSON 数据字段，不作为指令拼接。
- 超时：每次请求传入 `timeout=timeout_seconds`（由 graph 传入 `settings.llm_timeout_seconds`）；测试可注入 `http_client=httpx.Client(transport=httpx.MockTransport(...))`。

### 2. 响应解析与错误映射

- `response.raise_for_status()` 等价检查：状态码 ≥400 → `ProviderUnavailableError(f"DeepSeek API 返回 HTTP {status}")`（不携带响应体/密钥/prompt）。
- `httpx.TimeoutException` → `ProviderTimeoutError`；其他 `httpx.HTTPError`/JSON 解析失败/缺少 `choices[0].message.content` 字符串 → `ProviderUnavailableError`。
- 提取 `content` 文本；若整体被 ```json ... ``` 或 ``` ... ``` 围栏包裹则去掉围栏与首尾空白后再返回；其余格式问题交给 graph 的 Schema 校验/一次修复重试。
- 返回 `ProviderResult(text=content, provider="deepseek", model=响应 model 或 settings.llm_model, latency_ms=measured, usage=响应 usage 若为 dict 否则 {})`。
- 日志：provider 本身不打日志；应用层日志只记录白名单字段，不记录请求体/headers/响应原文；错误信息不含 key/prompt。无自动回退 mock。

### 3. 配置扩展

- `Settings` 增加 `llm_max_output_tokens: int = 2048`（环境变量 `LLM_MAX_OUTPUT_TOKENS`，校验 >0）、`llm_json_mode: bool = True`（`LLM_JSON_MODE` 解析 `true/false/1/0/yes/no`，非法值 ConfigError；空值回退默认）。
- `LLM_PROVIDER=deepseek` 的核心三项校验沿用；`LLM_PROVIDER=mock` 保持离线。
- `.env.example` 追加：
  ```env
  LLM_MAX_OUTPUT_TOKENS=2048
  LLM_JSON_MODE=true
  ```
  `LLM_MODEL=` 与 `LLM_API_KEY=` 保持为空占位，不写死真实 model id；`LLM_BASE_URL=https://api.deepseek.com` 仅为默认端点，探针阶段以实际环境为准。

### 4. Provider 工厂

- `create_provider(settings)`：`mock` → `MockProvider()`；`deepseek` → `DeepSeekProvider(settings)`；移除占位 `UnavailableProvider`（或不再使用；直接替换）。
- `DeepSeekProvider.name = "deepseek"`，`model` 属性返回 `settings.llm_model`（每次请求实际响应 model 可覆盖结果中的 model 字段）。
- 由于 `Settings.validate_settings` 在启动时已校验三项配置，`DeepSeekProvider` 构造时无需重复校验；仍可保留显式断言便于直接实例化。

### 5. M0.5 探针脚本

- `backend/scripts/deepseek_probe.py`（`python -m scripts.deepseek_probe`，从 `backend/` 运行；`scripts/__init__.py`）：
  - `run_probe(settings, provider=None) -> dict`：若 provider 未注入先要求 `settings.llm_provider == "deepseek"` 且配置齐全，否则抛出 `ConfigError`；构造最小 payload（一个固定 4–5 岁沉与浮模板的 grounding JSON + request + age_rules + system_prompt），调用 provider.generate；
  - 尝试 `json.loads(result.text)` 判断 `json_ok`；输出摘要 `{base_url, model, provider, latency_ms, json_ok, usage, status}`；不包含 key/prompt/raw text；异常返回 `{status:"error", error: type+message}` 并退出非 0。
  - `main(argv=None)`：加载 `load_settings()`；仅当 `settings.llm_provider == "deepseek"` 时运行，否则打印“请设置 LLM_PROVIDER=deepseek 及 LLM_API_KEY/LLM_MODEL”并退出 2；成功 0，异常 1。输出用 `json.dumps(..., ensure_ascii=False, indent=2)`，绝不打印 key。
- 本机无真实 key，实际 live 探针不在本变更验证范围；在 README 明确 run 命令与 `.env` 配置步骤，并标注 `LLM_MODEL` 需按 DeepSeek 控制台填写。

### 6. 测试策略

- 新增 `tests/test_deepseek_provider.py`：
  - mock transport 捕获请求：校验 URL、Authorization header（仅测试内断言，不写日志）、body 的 model/model id 来自 settings、messages[0] 为 system prompt、messages[1] 为 JSON 用户数据且包含 request/grounding/age_rules/repair_errors、max_tokens、response_format（json mode 开/关）。
  - 响应解析：正常 JSON、```json 围栏清理、usage/provider/model/latency 字段。
  - 错误：超时异常 → `ProviderTimeoutError`；HTTP 500 → `ProviderUnavailableError`；非 JSON 响应体/缺少 content → `ProviderUnavailableError`。
  - API 集成：`create_app(settings_deepseek, provider=DeepSeekProvider(settings, http_client=mock_client))`；生成成功返回 3 候选；响应/日志不含 dummy key/prompt；超时→504、500→503；repair_errors 透传成功路径（首次 invalid JSON、第二次合法）`repair_count=1`。
  - 配置：`LLM_MAX_OUTPUT_TOKENS`/`LLM_JSON_MODE` 默认与非法值校验；deepseek 缺 key/model 启动失败；mock 离线启动成功。
  - 探针：`run_probe` 使用注入的 DeepSeekProvider+mock transport 输出摘要且不含 key/prompt；provider 非 deepseek 时 main 返回 2。
  - 慢跑层：`run_slow_evaluation(settings=deepseek_settings, provider=DeepSeekProvider(..., mock_client))` 可生成 `provider="deepseek"` 的 `completed` 报告（可选增加一个用例），确保评测链路接入新 provider。
- 回归：既有 141 个测试全部通过；`mock` provider 相关测试不变。

## Risks / Trade-offs

- **真实 API 协议差异风险**：DeepSeek V4 Pro 的实际 `LLM_MODEL`、`response_format` 支持、价格与速率限制未在真实环境验证 → 通过可关闭的 `LLM_JSON_MODE` 与 `LLM_MODEL` 环境变量让部署侧调整，交付探针脚本供用户首次配 key 时核对；不宣称已完成真实模型验收。
- **httpx 直连而非官方 SDK**：需要自行处理重试/超时/响应格式；P0 仅一次调用 + graph 修复重试，错误映射简单明确；后续如需要流式/复杂重试再评估 SDK。
- **模型输出非 JSON/代码围栏**：provider 清理常见围栏，其余交给 Schema 校验 + 一次修复重试；仍失败返回 `SCHEMA_VALIDATION_FAILED`，不保存半成品。
- **secrets 泄漏**：provider 不打印请求/响应；测试断言响应/日志不含 key 与完整 prompt；探针只输出摘要。
- **无自动回退**：真实模型不可用时直接失败（PRD 要求，不静默切 mock），避免误以为真实模型可用。

## Migration Plan

无数据库/API schema 迁移；仅替换 provider 实现并新增配置项。实施顺序：配置与 `.env.example` → `DeepSeekProvider` 与工厂 → 探针脚本 → 测试 → README/ACCEPTANCE_MAP → 全量 pytest → 归档。回滚：移除 `DeepSeekProvider` 与配置字段、恢复占位实现即可；mock 模式不受影响。

## Open Questions

- 真实 DeepSeek V4 Pro 的 model id、响应格式（是否支持 `response_format=json_object`）、超时/成本需用户在 `.env` 配置 key/model 后运行 `python -m scripts.deepseek_probe` 核对并在后续记录到文档；本变更不伪造真实探针结果。
