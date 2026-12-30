# deepseek-provider Specification

## Purpose

实现 DeepSeek V4 Pro（OpenAI-compatible 接口）真实模型 provider：读取环境变量配置、构造并发送标准 chat-completions 请求、解析结构化 JSON 输出、正确映射超时与不可用错误，并确保 API key、完整 prompt 与模型原始响应不泄漏；同时提供可无网络测试的探针脚本。

## Requirements

### Requirement: DeepSeek OpenAI-compatible 请求与响应解析
当 `LLM_PROVIDER=deepseek` 时，provider MUST 向 `{LLM_BASE_URL}/chat/completions` 发送 `POST` JSON 请求：`Authorization: Bearer {LLM_API_KEY}`、`model={LLM_MODEL}`、消息包含教师助手 system prompt 与结构化 JSON 用户数据（学习请求、grounding、年龄门规则、prompt_version 与 repair_errors），并按配置附带 `response_format={"type":"json_object"}`（`LLM_JSON_MODE=true`）与 `max_tokens={LLM_MAX_OUTPUT_TOKENS}`；响应 MUST 解析 `choices[0].message.content` 为文本，返回 `provider="deepseek"`、实际 `model`、`latency_ms` 与 token 用量摘要；`LLM_MODEL` MUST NOT 在代码中写死默认模型 id。

#### Scenario: 成功调用并解析 JSON 候选
- **WHEN** mock HTTP transport 收到符合请求格式的 chat-completions 请求并返回 JSON 内容
- **THEN** provider 返回包含 `choices[0].message.content` 文本、`provider=deepseek`、响应 `model` 与 `latency_ms` 的结果

#### Scenario: 带代码围栏的 JSON 被清理
- **WHEN** 模型内容为 ```json 包裹的 JSON 文本
- **THEN** provider 去除围栏后返回可被后续 Schema 校验解析的 JSON 文本

### Requirement: DeepSeek 配置与校验
`Settings` SHALL 支持 `LLM_MAX_OUTPUT_TOKENS`（默认 8192，正整数）、`LLM_TIMEOUT_SECONDS`（默认 120，正整数）与 `LLM_JSON_MODE`（默认 true 的布尔配置）；`LLM_PROVIDER=deepseek` 时启动 MUST 校验 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 均非空，否则拒绝启动并报配置错误；`LLM_PROVIDER=mock` 时仍 MUST 可离线启动且不访问网络。

#### Scenario: 缺少 deepseek 关键配置时拒绝启动
- **WHEN** `LLM_PROVIDER=deepseek` 且缺少 `LLM_API_KEY` 或 `LLM_MODEL`
- **THEN** 配置加载抛出 `ConfigError`，服务不启动

#### Scenario: 可选配置读取与校验
- **WHEN** `LLM_MAX_OUTPUT_TOKENS=1024`、`LLM_JSON_MODE=false` 或传入非法值
- **THEN** 合法值被正确解析，非正数/非法布尔值触发配置错误

### Requirement: 超时/不可用错误映射与安全保密
DeepSeek 调用超时 MUST 抛出 `ProviderTimeoutError` 并映射为 API 504 `LLM_TIMEOUT`；HTTP 非 2xx、网络错误、非 JSON 响应体或缺少 `choices[0].message.content` MUST 抛出 `ProviderUnavailableError` 并映射为 API 503 `LLM_UNAVAILABLE`；provider MUST NOT 自动回退 mock；错误响应、日志、审计 MUST NOT 包含 `LLM_API_KEY`、完整 system prompt 或模型原始响应；修复重试时 MUST 将 `repair_errors` 透传给模型，且模型输出仍经过原有 Schema/来源/确定性安全审核。

#### Scenario: 模型超时与 HTTP 错误映射
- **WHEN** mock transport 分别触发超时异常与返回 HTTP 500
- **THEN** provider 分别抛出 `ProviderTimeoutError` 与 `ProviderUnavailableError`，生成接口分别返回 504 `LLM_TIMEOUT` 与 503 `LLM_UNAVAILABLE`

#### Scenario: 响应与日志不泄露密钥和 prompt
- **WHEN** 使用 dummy API key 与真实 provider 路径生成
- **THEN** 响应与捕获日志中不出现该 API key、完整 system prompt 或模型原始响应

#### Scenario: 修复重试透传校验错误
- **WHEN** 首次模型输出非法 JSON、第二次携带 `repair_errors` 成功
- **THEN** 第二次请求用户数据包含校验错误摘要，最终返回成功且 `repair_count=1`

### Requirement: M0.5 DeepSeek 探针脚本
`python -m scripts.deepseek_probe`（或等价脚本入口）SHALL 从当前配置调用 DeepSeek provider 发送一次最小 JSON 请求，输出 `base_url`、`model`、`latency_ms`、JSON 是否可解析、token 用量与成功/失败摘要，且 MUST NOT 输出 API key、完整 prompt 或原始模型响应；配置不完整或调用失败时 MUST 返回非 0 退出码并输出可读错误。

#### Scenario: 探针使用可用 provider 输出摘要
- **WHEN** 以注入的 mock transport/provider 运行探针
- **THEN** 返回结构化摘要（base_url/model/latency_ms/json_ok/usage），不含 API key 或完整 prompt

#### Scenario: 配置缺失时探针明确失败
- **WHEN** 未配置 deepseek 必要环境变量运行探针
- **THEN** 输出可读配置错误并以非 0 退出码结束，不尝试联网
