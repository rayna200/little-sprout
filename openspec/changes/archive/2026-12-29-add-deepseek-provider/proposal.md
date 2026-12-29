# Proposal

## Why

PRD 默认真实模型 provider 为 DeepSeek V4 Pro（OpenAI-compatible 接口），但当前 `LLM_PROVIDER=deepseek` 仍是占位实现（直接返回 `LLM_UNAVAILABLE`），无法在配置真实 API key 后完成生成，也无法运行慢跑层真实模型评测。需要实现可配置、可测试的 DeepSeek OpenAI-compatible provider adapter，并保证安全/错误映射不退化。

## What Changes

- 在 `backend/app/agent/provider.py` 实现 `DeepSeekProvider`：通过 OpenAI-compatible `POST {LLM_BASE_URL}/chat/completions` 调用真实模型，使用环境变量 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`（不写死 model id），发送 system prompt 与结构化 JSON 用户数据，解析 `choices[0].message.content`，返回文本/model/latency/usage；支持 `LLM_MAX_OUTPUT_TOKENS`、`LLM_JSON_MODE`（`response_format=json_object`）与 JSON 代码围栏清理。
- 修改 `create_provider`：`LLM_PROVIDER=deepseek` 返回 `DeepSeekProvider`；`mock` 保持离线默认。
- 错误映射与安全：超时 → `ProviderTimeoutError` → API `504 LLM_TIMEOUT`；HTTP 非 2xx/网络错误/响应格式异常 → `ProviderUnavailableError` → API `503 LLM_UNAVAILABLE`；不自动回退 mock；不记录/回显 API key、完整 prompt 或模型原始响应。
- 配置扩展：`LLM_MAX_OUTPUT_TOKENS`（默认 2048，正整数）与 `LLM_JSON_MODE`（默认 true）加入 `Settings`、校验与 `.env.example`；`LLM_PROVIDER=deepseek` 仍要求 `LLM_BASE_URL/LLM_API_KEY/LLM_MODEL` 非空。
- 新增 M0.5 探针脚本 `backend/scripts/deepseek_probe.py`：读取当前配置调用 provider 做一次最小 JSON 请求，输出 base_url/model/latency/JSON 可解析性/token 用量（不输出 key/完整 prompt），便于填入真实 key 后核对 model id/超时/成本。
- 补充 pytest（使用 `httpx.MockTransport`，不访问真实网络）：请求构造、响应解析、错误映射、修复重试错误透传、API 集成、密钥/提示词不泄漏、probe 脚本与慢跑层 provider 接入；更新 README / ACCEPTANCE_MAP。

**不在本变更范围：** 真实 API key 的实际联网探针（需用户提供 key 后运行脚本并人工核对 model id/成本）、Docker、最终演示/简历材料；不修改 mock 默认测试行为、不改安全审核/活动/家长业务契约。

## Capabilities

### New Capabilities

- `deepseek-provider`: DeepSeek V4 Pro OpenAI-compatible provider 调用、配置契约、响应解析、超时/不可用错误映射、密钥/提示词保密，以及 M0.5 探针脚本。

### Modified Capabilities

（无：既有 `activity-generation` 的 provider 接口与安全边界不变，真实 provider 只是替换实现。）

## Impact

- 修改：`backend/app/agent/provider.py`、`backend/app/core/config.py`、`backend/.env.example`、`backend/README.md`、`backend/tests/ACCEPTANCE_MAP.md`、根 `README.md`。
- 新增：`backend/scripts/deepseek_probe.py`、`backend/tests/test_deepseek_provider.py`。
- 依赖：复用已锁定的 `httpx`，不新增第三方依赖（不引入 openai SDK，避免依赖膨胀与两套调用栈）。
- 参考：`docs/PRD-v0.2.md` §7.3、§6.5、§13；`docs/Architecture-v0.1.md` §6 Provider 接口、§12.1、§14；`docs/Add-P0-Foundation-Gap-List-v0.1.md` M-03/M-08/M-12；`docs/Add-P0-Foundation-Gap-List-v0.1.md` Open Questions（真实 model id/JSON/超时/成本需探针核对）。
