# Graph Report - little-sprout  (2026-12-28)

## Corpus Check
- Corpus is ~38,216 words - fits in a single context window. You may not need a graph.

## Summary
- 278 nodes · 563 edges · 20 communities (11 shown, 9 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 109 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- 领域术语与核心模型
- 架构设计与 ADR
- OpenSpec 变更技能
- 安全规则与验收用例
- 内容目录与指南摘录
- PRD v0.1 早期定义
- 技术架构与固定生成流程
- 活动主题与内容模型
- 产品边界与红线
- Agent 配置与项目治理
- Issue 跟踪与 Triage 标签
- 产品定义与用户角色
- 里程碑与实施顺序
- 部署与本地运行
- 日志审计与健康检查
- 内容模型待核对事项
- 健康与可观测里程碑
- 关键用户故事

## God Nodes (most connected - your core abstractions)
1. `LittleSprout Session Handoff` - 35 edges
2. `LittleSprout Domain Glossary` - 32 edges
3. `幼儿科学活动安全规则 v0.1` - 18 edges
4. `产品需求文档 v0.2（决策收敛版）` - 15 edges
5. `10 个示例活动主题 v0.1` - 14 edges
6. `主题 × 年龄矩阵` - 14 edges
7. `产品需求文档 v0.1` - 14 edges
8. `伦理与威胁模型 v0.1` - 13 edges
9. `AGENTS.md Project Instructions` - 13 edges
10. `安全审核 safety_review` - 13 edges

## Surprising Connections (you probably didn't know these)
- `openspec-apply-change Skill` --semantically_similar_to--> `openspec-apply-change Skill (.zcode copy)`  [INFERRED] [semantically similar]
  .agents/skills/openspec-apply-change/SKILL.md → .zcode/skills/openspec-apply-change/SKILL.md
- `openspec-archive-change Skill` --semantically_similar_to--> `openspec-archive-change Skill (.zcode copy)`  [INFERRED] [semantically similar]
  .agents/skills/openspec-archive-change/SKILL.md → .zcode/skills/openspec-archive-change/SKILL.md
- `openspec-explore Skill` --semantically_similar_to--> `openspec-explore Skill (.zcode copy)`  [INFERRED] [semantically similar]
  .agents/skills/openspec-explore/SKILL.md → .zcode/skills/openspec-explore/SKILL.md
- `openspec-propose Skill` --semantically_similar_to--> `openspec-propose Skill (.zcode copy)`  [INFERRED] [semantically similar]
  .agents/skills/openspec-propose/SKILL.md → .zcode/skills/openspec-propose/SKILL.md
- `openspec-sync-specs Skill` --semantically_similar_to--> `openspec-sync-specs Skill (.zcode copy)`  [INFERRED] [semantically similar]
  .agents/skills/openspec-sync-specs/SKILL.md → .zcode/skills/openspec-sync-specs/SKILL.md

## Hyperedges (group relationships)
- **OpenSpec Change Lifecycle (Propose, Update, Apply, Sync, Archive)** — _agents_skills_openspec_propose_skill_propose, _agents_skills_openspec_update_change_skill_update_change, _agents_skills_openspec_apply_change_skill_apply_change, _agents_skills_openspec_sync_specs_skill_sync_specs, _agents_skills_openspec_archive_change_skill_archive_change, _agents_skills_openspec_explore_skill_explore [EXTRACTED 1.00]
- **Delta-to-Main Spec Sync Pipeline** — _agents_skills_openspec_archive_change_skill_archive_change, _agents_skills_openspec_archive_change_skill_delta_spec_sync_assessment, _agents_skills_openspec_sync_specs_skill_sync_specs, _agents_skills_openspec_sync_specs_skill_delta_spec, _agents_skills_openspec_sync_specs_skill_main_spec_format, _agents_skills_openspec_sync_specs_skill_intelligent_merging, _agents_skills_openspec_archive_change_skill_retire_capabilities [EXTRACTED 1.00]
- **Planning-Only vs Implementation Separation** — _agents_skills_openspec_propose_skill_propose, _agents_skills_openspec_propose_skill_planning_boundary, _agents_skills_openspec_explore_skill_explore, _agents_skills_openspec_explore_skill_explore_mode, _agents_skills_openspec_update_change_skill_update_change, _agents_skills_openspec_apply_change_skill_apply_change [INFERRED 0.85]
- **P0 generation-to-safety-review pipeline** — docs_prd_v0_2_m2_activity_generation, docs_prd_v0_2_m3_safety_review_engine, docs_architecture_v0_1_langgraph_fixed_workflow, docs_architecture_v0_1_safety_rule_engine, docs_safety_rules_v0_1_hard_block_rules, docs_adr_0003_deterministic_safety_gate_decision [INFERRED 0.85]
- **Teacher confirmation to parent feedback loop** — docs_prd_v0_2_core_flow, docs_prd_v0_2_m4_edit_approve_versioning, docs_prd_v0_2_m5_parent_tasks_feedback, docs_prd_v0_2_activity_states, docs_prd_v0_2_parent_task_feedback_states, docs_adr_0002_adult_mediated_ai_and_anonymous_data_decision [INFERRED 0.85]
- **Anonymity and child-privacy boundary** — docs_ethics_threat_model_v0_1_data_minimization, docs_adr_0002_adult_mediated_ai_and_anonymous_data_decision, docs_architecture_v0_1_auth_model, docs_prd_v0_2_safety_privacy_compliance, docs_p0_acceptance_cases_v0_1_access_token_cases [INFERRED 0.85]
- **Teacher-Parent Home-School Co-education Core Loop** — handoff_core_loop, glossary_teacher, glossary_candidate_activity, glossary_safety_review, glossary_approved, glossary_parent_task, glossary_parent_feedback, handoff_class_summary [EXTRACTED 1.00]
- **P0 Deterministic Safety Review and Immutable Approval Chain** — agents_llm_candidate_only, agents_deterministic_hard_block, glossary_safety_review, glossary_hard_block, glossary_activity_version, glossary_approved [EXTRACTED 1.00]
- **Content Root Governance and Grounded Template Pipeline** — content_readme_content_root, handoff_adr_0004_content_root, content_readme_domain_content_only, content_guidelines_readme_excerpt_schema, content_templates_readme_twelve_templates, agents_content_boundary [INFERRED 0.85]

## Communities (20 total, 9 thin omitted)

### Community 0 - "领域术语与核心模型"
Cohesion: 0.13
Nodes (39): 活动 activity, 活动版本 activity_version, 管理员 (Administrator), 匿名 (Anonymous), 已确认 approved, 归档 archived, 审计日志 audit_log, 候选活动 candidate (+31 more)

### Community 1 - "架构设计与 ADR"
Cohesion: 0.08
Nodes (22): ADR-0002: 成人中介 AI 与全匿名数据边界, ADR-0004: 幼儿内容统一放在独立 content/ 根目录, Domain Docs 约定, 开始工作前阅读清单, 数据与持久化设计, 目录结构, 技术架构 v0.1, 前端架构 (+14 more)

### Community 2 - "OpenSpec 变更技能"
Cohesion: 0.12
Nodes (23): openspec-apply-change Skill, Context and Operation Guidance Contract, OpenSpec Project Check, OpenSpec Store Selection Protocol, openspec-archive-change Skill, Delta Spec Sync Assessment, retire_capabilities Marker, openspec-explore Skill (+15 more)

### Community 3 - "安全规则与验收用例"
Cohesion: 0.15
Nodes (7): ADR-0003: 确定性安全门先于 LLM 结果落库/确认, 权限/Token/状态/隐私用例 ACL-01–12, 硬阻断/年龄/内容红线用例 SEC-01–20, Prompt 注入与红队用例 INJ-01–10, 告警/正向流程与一致性用例 FUNC-01–10, M6 班级汇总（P0 最小版）, 评测用例方向

### Community 4 - "内容目录与指南摘录"
Cohesion: 0.15
Nodes (14): Guideline Excerpt Record Fields, guidelines/ Public Guideline Excerpts README, content/ Content Root README, Pending Content Artifacts, templates/ Activity Templates README, P0 Twelve Core Activity Templates, 活动模板 activity_template, 年龄段 age_band (+6 more)

### Community 5 - "PRD v0.1 早期定义"
Cohesion: 0.10
Nodes (8): 数据模型（v0.1）, 产品需求文档 v0.1, 关键指标（v0.1）, 里程碑（v0.1）, 待确认事项（v0.1）, P0 范围（v0.1）, 目标用户与角色（v0.1）, MVP 验收清单

### Community 6 - "技术架构与固定生成流程"
Cohesion: 0.14
Nodes (7): ADR-0001: P0 采用 FastAPI + SQLite + 固定生成流程, API 与错误约定, 后端技术选型, 总体结构, 指南摘录模型, P0 API 设计（最小集）, 典型错误码

### Community 7 - "活动主题与内容模型"
Cohesion: 0.18
Nodes (15): 颜色变变变, 10 个示例活动主题 v0.1, 冰是怎么化的, 光与透明, 磁铁吸什么, 纸张站起来, 种子发芽, 影子变变变 (+7 more)

### Community 8 - "产品边界与红线"
Cohesion: 0.17
Nodes (7): 观察指标 (Observation Indicators), 3–6 岁儿童学习与发展指南, 幼儿园保育教育质量评估指南, 幼儿园工作规程, LittleSprout README, 防控儿童青少年近视核心知识十条, Reference Policy Documents

### Community 9 - "Agent 配置与项目治理"
Cohesion: 0.12
Nodes (7): First OpenSpec Change add-p0-foundation, Local Markdown Issue Tracker .scratch/, AGENTS.md Project Instructions, LittleSprout Project Positioning, Required Reading Before Changes, Five Default Triage Roles, ChemAI Reference Material Inventory

### Community 10 - "Issue 跟踪与 Triage 标签"
Cohesion: 0.47
Nodes (4): Issue tracker: Local Markdown, .scratch/ 本地 Markdown issue 约定, Triage Labels, 默认五角色 triage 标签

## Knowledge Gaps
- **37 isolated node(s):** `openspec-apply-change Skill (.zcode copy)`, `openspec-archive-change Skill (.zcode copy)`, `openspec-explore Skill (.zcode copy)`, `openspec-propose Skill (.zcode copy)`, `openspec-sync-specs Skill (.zcode copy)` (+32 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 63 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `产品需求文档 v0.2（决策收敛版）` connect `架构设计与 ADR` to `产品定义与用户角色`, `安全规则与验收用例`, `技术架构与固定生成流程`, `活动主题与内容模型`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **What connects `openspec-apply-change Skill (.zcode copy)`, `openspec-archive-change Skill (.zcode copy)`, `openspec-explore Skill (.zcode copy)` to the rest of the system?**
  _37 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `领域术语与核心模型` be split into smaller, more focused modules?**
  _Cohesion score 0.13131313131313133 - nodes in this community are weakly interconnected._
- **Why does `LittleSprout Session Handoff` connect `领域术语与核心模型` to `产品边界与红线`, `Agent 配置与项目治理`, `内容目录与指南摘录`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Should `架构设计与 ADR` be split into smaller, more focused modules?**
  _Cohesion score 0.08130081300813008 - nodes in this community are weakly interconnected._
- **Should `OpenSpec 变更技能` be split into smaller, more focused modules?**
  _Cohesion score 0.1225071225071225 - nodes in this community are weakly interconnected._
- **Should `安全规则与验收用例` be split into smaller, more focused modules?**
  _Cohesion score 0.14814814814814814 - nodes in this community are weakly interconnected._