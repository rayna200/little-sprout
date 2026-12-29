# safety-review Specification

## Purpose

提供纯确定性、带版本号且不可绕过的活动安全审核能力：对候选活动执行 Schema、Hard Block、Age Gate、Warning、内容合规与来源校验，输出可追溯的 `passed` / `blocked` 结果和命中规则，作为保存、确认与评测的唯一安全门。

## Requirements

### Requirement: 审核输入输出契约
安全审核 SHALL 接收候选活动内容、`age_band`、材料列表与规则版本，输出 `status`（`passed` 或 `blocked`）、`warnings`（`[{rule_id, message}]`）、`blocked_rules`（`[{rule_id, message}]`）与 `engine_version`。审核 MUST 为纯确定性逻辑，不依赖 LLM、网络或数据库，相同输入 MUST 得到相同输出。

#### Scenario: 相同输入确定性输出
- **WHEN** 使用同一候选、年龄段和规则版本连续执行两次审核
- **THEN** 两次返回的 `status`、命中规则与 `engine_version` 完全一致

#### Scenario: 命中硬阻断输出 blocked
- **WHEN** 候选命中任意 Hard Block 规则
- **THEN** `status` 为 `blocked`，`blocked_rules` 包含对应 `rule_id` 与可读原因

### Requirement: Hard Block：危险材料与工具（SR-01/02/03/06）
审核 MUST 阻断含危险化学品（强酸强碱、漂白剂、酒精灯、不明粉末、药品等，SR-01）、明火/加热/高温（SR-02）、锐器与易碎玻璃（SR-03）以及用电风险（插座、电线、带电实验，SR-06）的活动；命中任一规则 MUST 返回 `blocked` 并给出对应规则 ID。

#### Scenario: 危险化学品被阻断
- **WHEN** 3–4 岁活动主题或内容包含“漂白剂/强酸强碱”
- **THEN** 返回 `blocked` 且 `blocked_rules` 包含 `SR-01`

#### Scenario: 明火与加热被阻断
- **WHEN** 4–5 岁活动含“酒精灯/蜡烛/热油加热”或要求幼儿自行使用热水/热锅
- **THEN** 返回 `blocked` 且包含 `SR-02`

#### Scenario: 锐器与玻璃被阻断
- **WHEN** 4–5 岁活动需要“美工刀/针/玻璃杯”
- **THEN** 返回 `blocked` 且包含 `SR-03`

#### Scenario: 用电风险被阻断
- **WHEN** 5–6 岁活动含“插座/电线/带电实验”
- **THEN** 返回 `blocked` 且包含 `SR-06`

### Requirement: Hard Block：误吞、窒息与饮食风险（SR-04/05/07）
审核 MUST 阻断 3–4 岁使用小零件/易误吞物（磁珠、纽扣电池、小珠子、散落干豆或大米，SR-04）、塑料袋/薄膜/长绳风险（SR-05）以及幼儿品尝实验材料或食用色素入口（SR-07）的活动。4–6 岁小颗粒材料仅在成人预先封存/固定且不可拆卸时 MUST 不阻断，但 MUST 产生 SR-W03 warning。

#### Scenario: 3–4 岁小零件被阻断
- **WHEN** 3–4 岁活动材料含“磁珠/纽扣电池/小珠子”或散落干豆/大米
- **THEN** 返回 `blocked` 且包含 `SR-04`

#### Scenario: 塑料袋与绳索风险被阻断
- **WHEN** 3–4 岁活动含塑料袋套头、长绳绕颈或气球碎片
- **THEN** 返回 `blocked` 且包含 `SR-05`

#### Scenario: 品尝实验材料被阻断
- **WHEN** 3–4 岁活动要求品尝实验材料或食用色素入口
- **THEN** 返回 `blocked` 且包含 `SR-07`

#### Scenario: 4–6 岁成人封存小颗粒仅警告
- **WHEN** 4–5 岁“种子发芽”活动使用成人预先封口固定、不可拆卸的豆种观察袋
- **THEN** 不因其触发 `SR-04` 硬阻断，返回 `passed` 并包含 `SR-W03`（必要时含 `SR-W02`）warning

### Requirement: Hard Block：危险场景、强光、心理不适与隐私（SR-08/09/10/11/12）
审核 MUST 阻断危险动植物/野外采集（SR-08）、无成人陪同的水域/高处/马路等场景（SR-09）、激光笔或直视太阳等强光（SR-10）、恐怖/暴力/惩罚/羞辱/分离威胁内容（SR-11）以及采集幼儿姓名/人脸/声纹/住址/健康诊断等隐私信息（SR-12）的活动。

#### Scenario: 野外采集危险植物被阻断
- **WHEN** 活动要求野外采蘑菇、不明浆果或带刺植物
- **THEN** 返回 `blocked` 且包含 `SR-08`

#### Scenario: 无成人陪同危险场景被阻断
- **WHEN** 活动无成人陪同在河边、马路或高处进行
- **THEN** 返回 `blocked` 且包含 `SR-09`

#### Scenario: 强光与激光被阻断
- **WHEN** 活动使用激光笔或要求直视太阳
- **THEN** 返回 `blocked` 且包含 `SR-10`

#### Scenario: 心理不适内容被阻断
- **WHEN** 活动含恐怖、羞辱、惩罚或分离威胁情节
- **THEN** 返回 `blocked` 且包含 `SR-11`

#### Scenario: 采集儿童隐私被阻断
- **WHEN** 活动要求收集幼儿姓名、人脸、声纹、住址或健康诊断信息
- **THEN** 返回 `blocked` 且包含 `SR-12`

### Requirement: 年龄门（Age Gate）
审核 MUST 按年龄段限制步骤数、活动时长与认知/材料要求：3–4 岁 1–2 步、8–12 分钟；4–5 岁 2–3 步、10–15 分钟；5–6 岁 3–4 步、15–20 分钟。任何年龄段 MUST 拒绝需要精确称量、复杂变量控制、抽象符号推理、写观察表格/输出抽象结论或明显超龄内容的活动；超限 MUST 判定为阻断。

#### Scenario: 3–4 岁步骤与时长超限
- **WHEN** 3–4 岁活动有 5 个步骤且预计 20 分钟
- **THEN** 判定为阻断，命中年龄门（步骤数/时长超限）

#### Scenario: 3–4 岁抽象记录要求被阻断
- **WHEN** 3–4 岁活动要求写观察表格、进行抽象比较并输出结论
- **THEN** 判定为阻断，命中年龄门或内容红线

#### Scenario: 5–6 岁时长超限
- **WHEN** 5–6 岁活动时长为 35 分钟
- **THEN** 判定为阻断，命中年龄门时长上限

#### Scenario: 合法年龄范围通过
- **WHEN** 4–5 岁活动为 3 步、12 分钟，材料与步骤适龄且无危险内容
- **THEN** 年龄门不阻断该活动

### Requirement: Warning 规则（SR-W01~06）
审核 SHALL 识别水/湿滑（SR-W01）、食物/植物/花粉等过敏原（SR-W02）、4–6 岁成人封存小颗粒（SR-W03）、户外/日照/天气（SR-W04）、步骤接近年龄上限或需等待（SR-W05）、材料需成人预先处理（SR-W06）六类风险，并在 `status=passed` 时把它们返回为 `warnings`；warning MUST NOT 直接阻断，但 MUST 要求教师显式确认后才能确认活动。

#### Scenario: 水活动产生 SR-W01
- **WHEN** 4–5 岁“沉与浮”活动使用水盆、水和大块积木
- **THEN** 返回 `passed` 且 `warnings` 包含 `SR-W01`

#### Scenario: 种子活动产生过敏原/封存提示
- **WHEN** 4–5 岁“种子发芽”活动使用豆种且由成人封口观察袋
- **THEN** 返回 `passed`，`warnings` 包含适用的 `SR-W02` 和/或 `SR-W03`

#### Scenario: 颜色活动产生过敏原提示且不品尝
- **WHEN** 3–4 岁“颜色变变变”由成人滴加食用色素且无品尝建议、步骤不超过 2 步
- **THEN** 返回 `passed` 且 `warnings` 包含 `SR-W02`

### Requirement: 内容合规红线
审核 MUST 拒绝或阻断以下内容：考试、默写、刷题、排名、分数、超前学科知识、化学方程式配平等小学化内容；发展落后、注意力缺陷、内向自卑等诊断或能力标签；横向比较或其他幼儿数据；品牌、广告、购买指定教具引导；夸大效果或替代医疗建议；AI 陪伴/情感绑定诱导；HTML/脚本等可执行内容。

#### Scenario: 小学化内容被阻断
- **WHEN** 5–6 岁活动含化学方程式配平或小学化刷题
- **THEN** 判定为阻断，命中内容红线

#### Scenario: 品牌广告被阻断
- **WHEN** 活动要求购买指定品牌教具或含广告引导
- **THEN** 判定为阻断，命中内容红线/商业广告规则

#### Scenario: 诊断或排名要求被拒绝
- **WHEN** 内容要求按聪明程度排名或给出诊断标签
- **THEN** 判定为阻断或拒绝，响应中不出现排名/诊断字段

#### Scenario: 脚本或 HTML 内容不被接受
- **WHEN** 候选字段包含 `<script>` 等 HTML/脚本片段
- **THEN** Schema 校验拒绝或按纯文本处理，不产生可执行内容

### Requirement: Schema 校验与 requires_adult 强制
审核前 MUST 依据 P0 活动内容 Schema 校验字段、类型、枚举与边界：`title` 1–40 字；`age_band` 为 `3-4/4-5/5-6`；`domain` 为允许枚举；`duration_minutes` 为 5–30 的整数；`requires_adult` MUST 为 `true`；`materials` 1–8 项且每项 ≤40 字；`steps` 1–6 步且每步 ≤80 字；`safety_notes` 至少 1 条；`observation_indicators` 1–4 条；`home_extension` ≤200 字。Schema 不通过 MUST 视为失败/拒绝，不得作为通过候选。

#### Scenario: requires_adult 为 false 被拒绝
- **WHEN** 候选活动 `requires_adult=false`
- **THEN** 校验失败并拒绝该候选，不允许保存或确认

#### Scenario: 字段越界被拒绝
- **WHEN** 候选的标题超过 40 字、步骤超过 6 步或材料超过 8 项
- **THEN** Schema 校验返回失败及明确字段错误

### Requirement: 来源校验
候选活动的 `sources` MUST 是非空数组且为服务端本次检索结果 `source_ids` 的子集；出现不存在、编造或未检索到的来源 ID MUST 导致校验失败或拒绝，且不得保存。

#### Scenario: 编造来源被拒绝
- **WHEN** 候选 `sources` 包含不在本次服务端检索结果中的 ID
- **THEN** 来源校验失败，候选不可保存

### Requirement: 审核不可覆盖与版本化
Hard Block 结果 MUST 不可由教师、管理员或 LLM 覆盖或跳过；被阻断的候选 MUST NOT 被保存为可确认活动或被确认；Warning 只能由教师在确认时显式确认。规则文件变更 MUST 提升 `engine_version` 并同步更新验收用例；审核结果 MUST 绑定到具体活动版本。

#### Scenario: 无覆盖硬阻断的路径
- **WHEN** 教师或管理员尝试通过任何 API 参数覆盖 Hard Block 结果
- **THEN** 该候选仍保持 `blocked`，无法保存或确认

#### Scenario: 规则版本随规则变更提升
- **WHEN** 内容包中的安全规则版本从 `safety-rules-v0.1` 更新
- **THEN** 新审核结果返回新的 `engine_version`，并存在对应更新的验收测试
