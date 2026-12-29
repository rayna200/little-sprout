# Tasks

## 1. 配置与依赖

- [x] 1.1 在 `Settings` 增加 `llm_max_output_tokens`（默认 2048，正整数）与 `llm_json_mode`（默认 true，解析 true/false/1/0/yes/no，非法值报 ConfigError），更新 `.env.example`（`LLM_MAX_OUTPUT_TOKENS=2048`、`LLM_JSON_MODE=true`），并补配置测试（默认值、合法覆盖、非法值、deepseek 缺 key/model 拒绝、mock 离线通过）；验证：相关配置测试通过

## 2. DeepSeek Provider 实现

- [x] 2.1 在 `backend/app/agent/provider.py` 实现 `DeepSeekProvider`：构造 `{LLM_BASE_URL}/chat/completions` 请求（Bearer key、model、system prompt + JSON 用户数据、max_tokens、按配置 response_format json_object、timeout），解析 `choices[0].message.content`、去代码围栏、返回 provider/model/latency/usage；实现 `create_provider` 切换到 `DeepSeekProvider` 并移除占位实现；验证：模块可导入、mock provider 行为不变
- [x] 2.2 实现错误映射与保密：超时 → `ProviderTimeoutError`；HTTP 非 2xx/网络异常/非法响应体/缺少 content → `ProviderUnavailableError`；不打印 key/prompt/响应原文、无自动回退；验证：provider 单测覆盖所有错误分支

## 3. 探针脚本与评测接入

- [x] 3.1 新增 `backend/scripts/__init__.py` 与 `backend/scripts/deepseek_probe.py`（`run_probe(settings, provider=None)` 返回无密钥摘要、`main` 校验 deepseek 配置并输出 JSON 摘要/非 0 退出）；验证：探针单测覆盖成功摘要不含 key/prompt、配置非 deepseek/缺失返回非 0
- [x] 3.2 验证慢跑层 `evals.runner` 与真实 `DeepSeekProvider`（mock transport）可运行并输出 `provider=deepseek` 报告；验证：针对慢跑层或 provider 集成的测试通过

## 4. 测试、文档与回归

- [x] 4.1 新增 `backend/tests/test_deepseek_provider.py`：请求构造/headers/messages/repair_errors、响应解析与围栏清理、超时/HTTP 500/非法响应错误、API 集成生成成功与 504/503、repair 重试成功、响应与日志不含 dummy key/prompt；验证：新增测试全部通过
- [x] 4.2 更新 `backend/README.md`（DeepSeek 环境变量说明、探针命令与待真实 key 验证声明）、`backend/tests/ACCEPTANCE_MAP.md`（真实 provider 接入覆盖与真实 API 探针仍待 key 验证）、根 `README.md`（当前阶段/测试数）；验证：文档命令与实际配置一致
- [x] 4.3 运行完整 `backend` pytest（既有 141 + 新增用例）并记录结果；验证：`pytest -q` 全绿

## Workflow follow-up

- 实现、评审与测试完成后，按 OpenSpec archive 流程归档本变更并把 `deepseek-provider` delta spec 同步到 `openspec/specs/`。
- 归档后继续最后一步：Docker/演示/简历材料。
