# Spec Delta

## ADDED Requirements

### Requirement: 受控工具层与调用痕迹
固定生成流程 SHALL 通过白名单 `ToolRegistry` 调用服务端工具完成模板检索、指南检索、年龄门规则读取、候选 Schema/来源校验与确定性安全审核；模型 MUST NOT 自主选择、构造或执行外部工具，工具结果 MUST NOT 绕过 Schema/来源校验或安全审核。生成元数据 MUST 包含 `tool_calls` 摘要（工具名称、状态、耗时），且 MUST NOT 包含工具参数原文、完整 prompt、API key 或候选正文。

#### Scenario: 固定流程调用白名单工具并记录摘要
- **WHEN** 教师成功生成候选活动
- **THEN** 响应 `meta.tool_calls` 按固定流程记录模板/指南/年龄门/候选校验/安全审核工具的名称、成功状态与耗时，且候选与安全审核结果与既有行为一致

#### Scenario: 未注册工具或注入调用被拒绝
- **WHEN** 尝试调用白名单之外的任何工具名
- **THEN** 工具层拒绝调用并抛出错误，不执行任意函数或外部请求
