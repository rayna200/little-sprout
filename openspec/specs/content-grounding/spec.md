# content-grounding Specification

## Purpose

从仓库根目录 `content/` 只读加载幼儿科学活动模板、公开指南短摘录与安全规则，维护主题 × 年龄矩阵与稳定来源 ID，为生成、审核与评测提供统一、确定、可追溯的内容依据。

## Requirements

### Requirement: 内容根目录与只读加载
所有幼儿领域内容 SHALL 位于项目根目录 `content/`，至少包含 `content/safety_rules.yaml`、`content/templates/activity_templates.yaml` 与 `content/guidelines/` 下的指南摘录文件；服务启动时 MUST 以只读方式加载这些文件，缺失或格式非法时 MUST 启动失败并给出明确错误；系统 MUST NOT 通过 API 修改 `content/` 下的文件，内容中 MUST NOT 出现业务代码、真实儿童个人信息或复制教材/绘本全文。

#### Scenario: 启动时加载内容
- **WHEN** 服务使用仓库自带 `content/` 启动
- **THEN** 模板、指南摘录与安全规则均成功加载，加载结果包含内容版本与规则版本

#### Scenario: 内容文件缺失或非法
- **WHEN** `content/safety_rules.yaml` 或 `content/templates/activity_templates.yaml` 缺失、YAML 非法或缺少必需字段
- **THEN** 服务启动失败并返回明确的内容加载错误

### Requirement: P0 模板矩阵覆盖
内容数据 SHALL 提供 12 个 P0 活动模板（每个年龄档 4 个）：3–4 岁覆盖沉与浮、影子、声音、颜色；4–5 岁覆盖沉与浮、影子、磁铁、种子；5–6 岁覆盖磁铁、种子、纸张、光与透明。每个模板 MUST 仅绑定一个 `age_band`，`requires_adult` MUST 为 `true`，`status` MUST 为 `draft`；矩阵之外的 `(theme, age_band)` 组合 MUST 视为不支持。

#### Scenario: 模板数量与矩阵校验
- **WHEN** 检查加载后的模板集合
- **THEN** 共有 12 个模板，每个年龄档 4 个，覆盖上述主题且每个模板只绑定一个年龄段

#### Scenario: 未开放的主题年龄组合
- **WHEN** 请求 3–4 岁使用“光与透明”主题
- **THEN** 主题-年龄矩阵判定为不支持，生成接口返回 400 `THEME_AGE_NOT_SUPPORTED`

### Requirement: 模板与指南字段及稳定来源 ID
每个模板 SHALL 包含 `id`、`title`、`theme`、`age_bands`、`domain`、`duration_minutes`、`requires_adult`、`materials`、`steps`、`safety_notes`、`observation_indicators`、`home_extension`、`safety_rule_refs`、`source_ids`、`version`、`status`；指南摘录 MUST 包含稳定 `id`、`title`、`issuer`、`year`、`document_no`、`excerpt`、`tags`、`license_note`。来源 ID MUST 稳定且带类型前缀（模板 `template:`、指南 `guide:`）；模板引用的来源 ID MUST 能在当前内容包中解析；指南 MUST 仅为不超过一屏的必要短摘录并标注来源。

#### Scenario: 模板引用来源可解析
- **WHEN** 校验所有模板的 `source_ids` 与 `safety_rule_refs`
- **THEN** 每个引用都能在内容包的模板、指南或安全规则中找到对应 ID，不存在悬空引用

#### Scenario: 指南摘录包含来源元数据
- **WHEN** 检查每条指南摘录
- **THEN** 均包含发布机构、年份、文号、短摘录正文、标签与版权说明字段，且不包含全文复制

### Requirement: 确定性检索
系统 SHALL 根据 `age_band`、`theme` 与 `materials` 对内容包执行确定性标签/关键词检索，返回匹配的模板与相关指南摘录及其 `source_ids`；相同输入 MUST 得到相同来源集合，检索 MUST NOT 依赖网络、embedding 或随机性；生成或保存时引用的 `sources` MUST 是本次检索结果 `source_ids` 的子集。

#### Scenario: 匹配模板与指南
- **WHEN** 以 4–5 岁、主题“沉与浮”、材料包含“水盆/水/积木”检索
- **THEN** 返回 4–5 岁沉与浮模板与对应指南摘录的来源 ID，且重复调用结果一致

#### Scenario: 来源子集约束
- **WHEN** 候选活动的 `sources` 包含一个未出现在本次检索结果中的 ID
- **THEN** 来源校验失败，该候选被视为无效或被拒绝

### Requirement: 安全规则内容文件
`content/safety_rules.yaml` SHALL 定义规则版本 `engine_version`、Hard Block 规则 SR-01~12、Warning 规则 SR-W01~06、年龄门限制（各年龄段步骤数与时长范围）、内容红线关键词与材料风险配置；内容加载器 MUST 暴露规则版本供健康检查、审核结果与评测引用；规则文件缺失或版本缺失时 MUST 启动失败。

#### Scenario: 加载规则版本与规则集合
- **WHEN** 读取 `content/safety_rules.yaml`
- **THEN** 可获得 `engine_version = "safety-rules-v0.1"`、12 条 Hard Block 规则、6 条 Warning 规则及三个年龄段的步骤/时长限制

#### Scenario: 规则版本缺失
- **WHEN** `content/safety_rules.yaml` 缺少 `engine_version` 或必需的 SR 规则定义
- **THEN** 服务启动失败并报告内容/规则加载错误
