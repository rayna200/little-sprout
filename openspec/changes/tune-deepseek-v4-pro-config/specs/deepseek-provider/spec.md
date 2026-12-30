# Spec Delta

## MODIFIED Requirements

### Requirement: DeepSeek 配置与校验
`Settings` SHALL 支持 `LLM_MAX_OUTPUT_TOKENS`（默认 8192，正整数）、`LLM_TIMEOUT_SECONDS`（默认 120，正整数）与 `LLM_JSON_MODE`（默认 true 的布尔配置）；`LLM_PROVIDER=deepseek` 时启动 MUST 校验 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 均非空，否则拒绝启动并报配置错误；`LLM_PROVIDER=mock` 时仍 MUST 可离线启动且不访问网络。

#### Scenario: 缺少 deepseek 关键配置时拒绝启动
- **WHEN** `LLM_PROVIDER=deepseek` 且缺少 `LLM_API_KEY` 或 `LLM_MODEL`
- **THEN** 配置加载抛出 `ConfigError`，服务不启动

#### Scenario: 可选配置读取与校验
- **WHEN** `LLM_MAX_OUTPUT_TOKENS=1024`、`LLM_JSON_MODE=false` 或传入非法值
- **THEN** 合法值被正确解析，非正数/非法布尔值触发配置错误
