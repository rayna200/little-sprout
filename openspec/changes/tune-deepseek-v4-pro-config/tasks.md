# Tasks

## 1. 配置默认值与传播

- [x] 1.1 更新 `app/core/config.py`、`app/agent/provider.py`、`.env.example`、`docker-compose.yml` 的 LLM 超时/最大输出 token 默认值与示例值为 120/8192，并更新 `tests/test_deepseek_provider.py`、`tests/test_deploy_config.py` 断言；验证：相关测试通过
- [x] 1.2 更新 `backend/scripts/demo_flow.py` HTTP 超时 180 秒及 `backend/README.md`、`docs/Architecture-v0.1.md` 配置说明；验证：文档与实际配置一致

## 2. 真实 DeepSeek 验证与文档

- [x] 2.1 使用本地 `.env`（不提交）运行 `python -m scripts.deepseek_probe`，确认 model id `deepseek-v4-pro`、JSON 可解析、记录延迟/usage；验证：退出码 0
- [x] 2.2 重启服务后执行真实 DeepSeek 生成与 18 步 `scripts.demo_flow` 冒烟；验证：生成 200/3 候选 passed、demo_flow 18 步退出码 0
- [x] 2.3 运行 `python -m evals.runner --layer slow` 真实慢跑评测并生成报告；验证：报告写入 `evals/reports/slow-*.json`，如实记录结果与 `human_scores=null`
- [x] 2.4 更新 `docs/Resume-Demo-v0.1.md`、`docs/Resume.md` 的真实 DeepSeek 验证事实/未验证边界，运行后端全量 pytest，提交并推送 GitHub，同步 spec 并归档本变更
