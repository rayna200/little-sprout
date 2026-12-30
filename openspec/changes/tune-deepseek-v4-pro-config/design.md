# Design

## Context

真实 DeepSeek V4 Pro 探针（`scripts.deepseek_probe`）：`json_ok=true`、`latency_ms=19003`、completion 1252 tokens（reasoning 1099）。真实 3 候选生成：直接调用 `chat/completions` 时 reasoning 2603 tokens + content 2365 chars，finish_reason=stop，total completion 3498 tokens，耗时约 52.6 秒；原 `max_tokens=2048` 条件下 API 输出被截断为非完整 JSON，触发 `SCHEMA_VALIDATION_FAILED`。

## Decisions

1. **默认值调整**：`LLM_TIMEOUT_SECONDS` 默认 120，`LLM_MAX_OUTPUT_TOKENS` 默认 8192。8192 为实测 3498 tokens 留有余量，同时避免超长输出成本失控；若模型异常冗长仍由 Schema/安全审核与超时保护兜底。
2. **配置传播**：`.env.example` 与 `docker-compose.yml` 同步为 120/8192，避免部署配置重新引入截断；本地 `.env` 已手动更新（不提交）。provider 的方法默认 `timeout_seconds` 同步为 120。
3. **演示客户端超时**：`scripts.demo_flow` 的 `httpx.Client(timeout=...)` 提升为 180 秒，覆盖真实模型生成（实测 36–53 秒）与请求波动；不改变步骤顺序与输出格式。
4. **真实验证事实**：探针与真实生成、18 步 demo_flow 实际结果写入 `docs/Resume-Demo-v0.1.md` 与 `docs/Resume.md`；慢跑层真实报告在运行完成后记录，不伪造人工 rubric 分数。

## Risks / Trade-offs

- 真实模型响应时间与 token 用量受输入/推理影响，固定默认值只是保守配置；超时/截断仍会映射 `LLM_TIMEOUT` 或 `SCHEMA_VALIDATION_FAILED`，不会静默成功。
- 慢跑层 20 个用例逐条真实调用耗时较长；报告以实际执行结果为准，`human_scores` 仍为 null。
