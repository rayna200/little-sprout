# ADR-0001: P0 采用 FastAPI + SQLite + 固定生成流程

- 状态：Accepted
- 日期：2026-12-28

## 背景

项目是个人简历用的幼儿科学活动 MVP，需要在本机 Windows 上容易运行、易测试，并体现 AI 应用工程能力。ChemAI 有 50+ 端点、48 工具、多 Agent/MCP/Redis 等复杂度，不适合直接继承。

## 决定

1. 后端采用 FastAPI + Pydantic v2 + SQLAlchemy 2 + SQLite（WAL），单进程单容器。
2. 生成流程采用 LangGraph 固定小流程：`normalize → retrieve → generate → validate → safety_review → response`。
3. 不做自由 ReAct、多 Agent、MCP 外部工具、意图分类器；P0 用同步请求，不做逐 Token SSE。
4. 模型 provider 做最小抽象：`mock` 用于测试/离线演示；`deepseek` 走 OpenAI-compatible API（DeepSeek V4 Pro，model id 通过 `LLM_MODEL` 配置）。
5. 不引入 Redis、PostgreSQL、Chroma、torch 等 P0 非必需基础设施。

## 后果

- 优点：依赖少、启动快、测试可完全离线、安全和业务逻辑可确定性验证。
- 代价：不适合高并发/多实例生产部署；P0 定位为演示项目，真实生产化需另立 ADR。
