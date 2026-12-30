# 个人简历（草稿）

> GitHub：[rayna200](https://github.com/rayna200) ｜ 项目链接：[LittleSprout / 芽芽科学](https://github.com/rayna200/little-sprout)  
> 说明：带【】的个人信息、工作/教育经历请按实际情况填写；以下项目经历均基于仓库中已实现并验证的内容。

## 基本信息

- 姓名：【待填写】
- 电话：【待填写】
- 邮箱：【待填写】
- 所在地：【待填写】
- 求职意向：Python 后端开发 / AI 应用开发（LLM 工程化方向）

## 个人优势

- 能够独立完成从需求拆解、架构设计、规格文档到后端、前端、测试与部署配置的全栈交付。
- 熟悉 LLM 应用工程化：结构化输出、Provider 抽象、确定性安全审核、Prompt 注入防护与双轨评测。
- 注重可验证结果与边界意识：用自动化测试、审计日志、权限隔离与 OpenSpec/ADR 管理复杂约束。

## 专业技能

- **后端**：Python 3.13、FastAPI、Pydantic v2、SQLAlchemy 2、SQLite（WAL）、PyJWT、bcrypt、httpx、pytest
- **LLM / Agent**：LangGraph 固定流程、OpenAI-compatible Provider 适配、JSON 结构化输出与修复重试、提示词注入防护、确定性护栏、双轨评测
- **前端**：React 18、Vite、TypeScript、Ant Design 5、React Router
- **工程化**：显式网关分层、统一错误响应与 request_id、限流、结构化日志、审计日志、OpenSpec、ADR、Docker 多阶段配置、Git

## 项目经历

### 芽芽科学 / LittleSprout — 幼儿园科学探究活动生成与家园共育助手

- **项目类型**：个人全栈项目 / 可演示 MVP
- **项目链接**：https://github.com/rayna200/little-sprout
- **时间**：2026.12
- **项目简介**：面向 3–6 岁幼儿园教师的科学探究活动生成、安全审核与家园共育助手。教师选择班级、主题与材料后生成 3 个候选活动，经 Schema/来源校验与确定性安全审核后保存、编辑、确认，再生成匿名家长任务并收集反馈；管理员可查看只读运营数据、评测结果并维护受控资源库。
- **核心工作**：
  - 设计 FastAPI + SQLite + React 18/Vite/TypeScript/Ant Design 5 的分层架构，抽取显式网关层统一承载 request_id、请求体限制、日志脱敏、异常处理、限流与鉴权依赖；路由、Schema、Service、Model、Agent 分层清晰。
  - 设计并实现确定性安全审核引擎：12 条 Hard Block、三年龄段 Age Gate、6 类 Warning、内容红线与来源校验；强制“LLM 只生成候选 + 教师显式确认 + approved 不可变”，安全规则由确定性代码执行且不可被模型/管理员覆盖。
  - 实现 LangGraph 固定生成流程（normalize → retrieve → generate → validate → safety_review → response）与白名单受控 ToolRegistry（模板/指南检索、年龄门规则、候选校验、确定性安全审核 5 个工具，`meta.tool_calls` 记录调用摘要），抽离 mock/DeepSeek OpenAI-compatible Provider，支持 JSON 模式、一次修复重试、超时/不可用错误映射与密钥脱敏；使用真实 DeepSeek V4 Pro（API model id `deepseek-v4-pro`）完成探针、工具化 3 候选生成与 18 步演示脚本验证，并针对 reasoning tokens 调整超时（120s）与输出预算（8192 tokens）。
  - 建立教师视角内容质量评测：定义 `teacher-content-rubric-v1`（年龄适配/材料可获得性/步骤可执行性/安全提示完整性/教师是否愿意使用，1–5 分，单维 ≥3 且平均 ≥3.5 通过），扩展慢跑报告记录完整候选内容与 `human_score_summary`，实现 `python -m evals.rubric template/merge` 严格校验全部用例评分并聚合各维度均值与通过率；未评分用例保持 `human_scores=null`。
  - 实现匿名家长任务链路：32 字节随机 token 仅存 SHA-256、7 天过期、可撤销、无效/过期/撤销统一 404、响应白名单、反馈唯一 upsert 与班级六桶匿名汇总；全链路审计脱敏与日志 token 路径遮蔽。
  - 实现管理端只读运营 API（overview/audit-logs/safety-rules/content-sources/eval-runs）与受控资源库：新增独立 `resources` 表与 8 个管理员接口，支持指南摘录/活动模板/参考资料 CRUD、搜索筛选、版本号、`draft → reviewed → archived`、JSON 导入导出、组织隔离、审计与网关写限流；新增 `/admin/resources` 管理页，明确 `content/` 与 `resources` 单一真源边界（ADR-0005）。
  - 建立双轨评测与 OpenSpec 规格体系：18 个能力规格 / 96 条 Requirement、10 个已完成变更归档；快跑层 26 条确定性安全/适龄/权限用例，慢跑层 10 正常 + 10 红队样例及 JSON 报告（真实 DeepSeek V4 Pro 报告 20/20 用例无执行错误、59/60 候选通过安全审核、1 个被确定性规则阻断，完整候选内容与 rubric 元数据已记录，human_scores 待人工评审）；提供端到端演示脚本、浏览器 E2E 截图与 Docker 单容器配置（静态校验）。
- **项目成果 / 验证**：
  - 后端 pytest **168 passed**，覆盖安全阻断、Prompt 注入、权限/token、活动状态机、家长匿名链路、管理端/资源库、受控工具层与内容质量 rubric 工作流等自动化用例。
  - 快跑层确定性评测 **26/26 passed**；前端 `npm run build` 通过；端到端演示脚本 **18 步通过**（mock 与真实 DeepSeek V4 Pro 均验证），浏览器 E2E 覆盖登录、教师生成/详情/班级汇总、家长匿名页、管理只读与资源库 CRUD/搜索/导出提示。
  - 真实 DeepSeek V4 Pro 探针 `json_ok=true`、约 19s（completion 1252 tokens，含 reasoning 1099）；真实单次 3 候选生成约 36.7s、工具化生成 30.3s（`meta.tool_calls` 9 次全部 `ok`）；真实慢跑评测 20/20 用例无执行错误，60 候选中 59 通过安全审核、1 被确定性规则阻断（单用例平均 34.1s）；密钥仅通过环境变量读取，不进入日志/响应/仓库。
- **技术栈**：Python、FastAPI、Pydantic v2、SQLAlchemy 2、SQLite、LangGraph、httpx、pytest、React 18、Vite、TypeScript、Ant Design 5、Docker（配置）、OpenSpec

## 工作经历

【待填写：公司 / 职位 / 时间 / 主要职责与成果】

## 教育经历

【待填写：学校 / 专业 / 学历 / 时间】

## 其他

- GitHub：https://github.com/rayna200
- 项目仓库：https://github.com/rayna200/little-sprout
- 演示材料：[Resume-Demo-v0.1.md](Resume-Demo-v0.1.md) ｜ [浏览器 E2E 截图](screenshots/)
