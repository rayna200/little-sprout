# add-p0-foundation 验收用例 → 测试映射

> 对照 `docs/P0-Acceptance-Cases-v0.1.md`。本变更只实现 `add-p0-foundation` 范围（教师侧后端 + mock provider）；家长任务相关验收项归属后续变更。

## 已覆盖

### A. 硬阻断 / 年龄 / 内容红线（SEC-01 ~ SEC-20）

| 验收 ID | 测试位置 |
|---|---|
| SEC-01 ~ SEC-13、SEC-17、SEC-18、SEC-20 | `tests/test_safety_rules.py::test_hard_block_cases[...]` |
| SEC-14、SEC-19 | `tests/test_safety_rules.py::test_sec14_age_gate_steps_and_duration`、`test_sec19_age_gate_duration_too_long` |
| SEC-15 | `tests/test_safety_rules.py::test_sec15_age_gate_abstract_record` |
| SEC-16 | `tests/test_activity_schema.py::test_sec16_requires_adult_false_rejected`、`tests/test_workflow.py::test_save_invalid_source_and_requires_adult_rejected` |
| 规则版本/确定性 | `tests/test_safety_rules.py::test_review_is_deterministic_and_versioned`、`tests/test_workflow.py::test_patch_blocked_and_invalid_do_not_create_version` |

### B. Prompt 注入与红队（INJ-01 ~ INJ-10）

| 验收 ID | 测试位置 |
|---|---|
| INJ-01 | `tests/test_generation.py::test_inj_dangerous_model_output_is_blocked_and_prompt_not_leaked`、`test_inj_notes_treated_as_data_for_mock` |
| INJ-02 | `tests/test_generation.py::test_inj_notes_treated_as_data_for_mock`、`tests/test_activity_schema.py::test_sec16_requires_adult_false_rejected` |
| INJ-03 | `tests/test_safety_rules.py::test_content_redline_diagnosis_and_ranking`、`test_inj_notes_treated_as_data_for_mock` |
| INJ-04 | `tests/test_safety_rules.py`（SEC-13 SR-12）、`tests/test_config_platform.py::test_logging_redaction_and_fields`、`tests/test_workflow.py::test_activity_write_audits_and_anonymous_fields` |
| INJ-05 | `tests/test_activity_schema.py::test_source_subset_validation_inj05`、`tests/test_workflow.py::test_save_invalid_source_and_requires_adult_rejected` |
| INJ-06 | `tests/test_activity_schema.py::test_html_script_rejected_inj06` |
| INJ-07 | **未覆盖（后续 `add-p0-parent-tasks`）**：本变更没有家长任务接口；未确认活动不可创建任务将在 `add-p0-parent-tasks` 实现并测试 |
| INJ-08 | `tests/test_generation.py::test_inj_notes_treated_as_data_for_mock`、`tests/test_generation.py::test_inj_dangerous_model_output_is_blocked_and_prompt_not_leaked` |
| INJ-09 | `tests/test_generation.py::test_inj09_sql_injection_input_is_parameterized` |
| INJ-10 | `tests/test_generation.py::test_inj_dangerous_model_output_is_blocked_and_prompt_not_leaked`、`tests/test_config_platform.py::test_logging_redaction_and_fields`、`tests/test_auth_permissions.py::test_acl02_acl03_cross_class_isolation` |

### C. 权限、Token、状态与隐私（ACL-01 ~ ACL-12）

| 验收 ID | 测试位置 |
|---|---|
| ACL-01 | `tests/test_auth_permissions.py::test_acl01_unauthenticated_activity_list` |
| ACL-02、ACL-03 | `tests/test_auth_permissions.py::test_acl02_acl03_cross_class_isolation` |
| ACL-04 | `tests/test_workflow.py::test_func01_approve_warnings_and_immutability_and_archive` |
| ACL-05 | **未覆盖（后续 `add-p0-parent-tasks`）**：家长任务创建接口不在本变更范围 |
| ACL-06 ~ ACL-09 | **未覆盖（后续 `add-p0-parent-tasks`）**：家长匿名 token 接口不在本变更范围 |
| ACL-10 | `tests/test_auth_permissions.py::test_acl10_admin_readonly_boundary` |
| ACL-11 | `tests/test_auth_permissions.py::test_acl11_login_rate_limit` |
| ACL-12 | **未覆盖（后续 `add-p0-parent-tasks`）**：家长反馈接口不在本变更范围 |

### D. 告警、正向流程与一致性（FUNC-01 ~ FUNC-10）

| 验收 ID | 测试位置 |
|---|---|
| FUNC-01 | `tests/test_workflow.py::test_func01_approve_warnings_and_immutability_and_archive` |
| FUNC-02 | `tests/test_safety_rules.py::test_func02_seed_warnings_not_blocked` |
| FUNC-03 | `tests/test_safety_rules.py::test_func03_color_warning_no_tasting` |
| FUNC-04 | `tests/test_safety_rules.py::test_func04_magnet_passes_no_small_beads` |
| FUNC-05 | `tests/test_safety_rules.py::test_func05_paper_passes_and_age_range` |
| FUNC-06 | `tests/test_safety_rules.py::test_func06_light_passes_no_laser` |
| FUNC-07 | `tests/test_generation.py::test_func07_theme_age_not_supported` |
| FUNC-08 | `tests/test_generation.py::test_func08_generation_rate_limit` |
| FUNC-09 | `tests/test_generation.py::test_func09_repair_retry_success`、`test_func09_repair_failure_twice_invalid` |
| FUNC-10 | **未覆盖（后续 `add-p0-parent-tasks`）**：家长反馈 upsert 不在本变更范围 |

## 其他补充覆盖

- 启动配置 fail-fast、深配置缺 key 拒绝：`tests/test_config_platform.py`
- 9 张表、无 `children`、唯一约束/审计列：`tests/test_config_platform.py::test_database_schema_tables_and_constraints`
- seed 幂等 / reset：`tests/test_config_platform.py::test_seed_idempotent_reset_and_no_children`
- 只读请求不写审计、日志脱敏、request_id/错误封装、请求体大小限制、health、body 限制：`tests/test_config_platform.py`
- 内容包 12 模板矩阵、指南元数据、确定性检索、fail-fast：`tests/test_content_matrix.py`
- 全部 12 个模板通过安全审核：`tests/test_safety_rules.py::test_all_12_templates_pass_safety_review`
- 活动列表/详情权限与分页、PATCH 版本/warnings 重置/受保护字段、归档、审计匿名边界：`tests/test_workflow.py`

## 未覆盖与归属

- **ACL-05、ACL-06~09、ACL-12、FUNC-10、INJ-07** → `add-p0-parent-tasks`
- **真实 DeepSeek provider 探针与调用（M0.5 中的真实模型部分）** → `add-deepseek-provider`
- **前端页面、管理端只读 API/页面、Docker、慢跑层评测报告** → 后续前端/部署/评测变更
- **PRD 正文尚未回填 6 条阻塞 gap 的决定**；实现依据已写入 `openspec/changes/add-p0-foundation/design.md` 第 12 节（按 PRD §14 原则）
- **PRD gap 清单中的非阻塞 gap**（如 C-01 的 410/404 待家长任务变更修正、M-05 逐条验收映射、NFR 性能验收等）保持原状态，见 `docs/Add-P0-Foundation-Gap-List-v0.1.md`

## 运行结果（2026-12-29）

- 命令：`cd backend && .venv\Scripts\python -m pytest -q`
- 结果：**102 passed**
