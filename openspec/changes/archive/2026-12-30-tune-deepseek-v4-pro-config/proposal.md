# Proposal

## Why

使用真实 DeepSeek V4 Pro（model id `deepseek-v4-pro`）验证时发现：该模型返回 `reasoning_content` 且 3 候选生成实际消耗约 3498 completion tokens；原默认 `LLM_MAX_OUTPUT_TOKENS=2048` 会导致输出截断、Schema 校验失败，原 `LLM_TIMEOUT_SECONDS=45` 也低于真实请求的 36–53 秒耗时。配置示例与 docker-compose 仍使用旧值，`scripts.demo_flow` 的 HTTP 客户端超时 30 秒也不足以覆盖真实模型生成。

## What Changes

- 将 `LLM_MAX_OUTPUT_TOKENS` 默认值/示例值从 2048 调整为 8192，`LLM_TIMEOUT_SECONDS` 默认值/示例值从 45 调整为 120；同步 `Settings`、`.env.example`、`docker-compose.yml`、provider 方法默认参数、README/Architecture 文档与相关测试。
- `scripts.demo_flow` HTTP 客户端超时从 30 秒调整为 180 秒，并已用真实 DeepSeek 跑通 18 步演示。
- 记录真实 DeepSeek 探针与生成验证结果（model id、延迟、usage、JSON/安全审核通过情况）到演示/简历文档；不改变请求结构、安全规则、Schema 或业务接口。

**不在本变更范围：** 改动真实模型 prompt/schema、增加重试次数、修改安全规则、联网评分标准或自动回退 mock。

## Capabilities

### Modified Capabilities

- `deepseek-provider`: 修改“DeepSeek 配置与校验”要求，将默认 `LLM_MAX_OUTPUT_TOKENS` 调整为 8192，并明确 `LLM_TIMEOUT_SECONDS` 默认 120。

## Impact

- 后端：`app/core/config.py`、`app/agent/provider.py`、`scripts/demo_flow.py`、`.env.example`、相关测试。
- 部署：`docker-compose.yml`。
- 文档：`backend/README.md`、`docs/Architecture-v0.1.md`、`docs/Resume-Demo-v0.1.md`、`docs/Resume.md`。
- 本地 `.env`（不提交）配置真实 `LLM_PROVIDER=deepseek`、`LLM_MODEL=deepseek-v4-pro`、`LLM_TIMEOUT_SECONDS=120`、`LLM_MAX_OUTPUT_TOKENS=8192`；密钥不进入仓库。
