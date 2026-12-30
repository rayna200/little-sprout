# P0 验收用例 → 测试映射（foundation + parent-tasks）

> 对照 `docs/P0-Acceptance-Cases-v0.1.md`。P0 全部变更（foundation、parent-tasks、admin-evals、frontend、deepseek、deploy-demo、gateway-layering、admin-resources）已覆盖下列验收项与补充能力；未验证边界见 `docs/Resume-Demo-v0.1.md`。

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
| INJ-07 | `tests/test_parent_tasks.py::test_inj07_notes_cannot_bypass_teacher_confirmation`、`test_acl05_create_parent_task_requires_approved_and_archived` |
| INJ-08 | `tests/test_generation.py::test_inj_notes_treated_as_data_for_mock`、`tests/test_generation.py::test_inj_dangerous_model_output_is_blocked_and_prompt_not_leaked` |
| INJ-09 | `tests/test_generation.py::test_inj09_sql_injection_input_is_parameterized` |
| INJ-10 | `tests/test_generation.py::test_inj_dangerous_model_output_is_blocked_and_prompt_not_leaked`、`tests/test_config_platform.py::test_logging_redaction_and_fields`、`tests/test_auth_permissions.py::test_acl02_acl03_cross_class_isolation` |

### C. 权限、Token、状态与隐私（ACL-01 ~ ACL-12）

| 验收 ID | 测试位置 |
|---|---|
| ACL-01 | `tests/test_auth_permissions.py::test_acl01_unauthenticated_activity_list` |
| ACL-02、ACL-03 | `tests/test_auth_permissions.py::test_acl02_acl03_cross_class_isolation` |
| ACL-04 | `tests/test_workflow.py::test_func01_approve_warnings_and_immutability_and_archive` |
| ACL-05 | `tests/test_parent_tasks.py::test_acl05_create_parent_task_requires_approved_and_archived` |
| ACL-06 | `tests/test_parent_public.py::test_acl06_parent_public_snapshot_anonymous_whitelist` |
| ACL-07、ACL-08、ACL-09 | `tests/test_parent_public.py::test_acl07_acl08_acl09_uniform_404_for_expired_revoked_random` |
| ACL-10 | `tests/test_auth_permissions.py::test_acl10_admin_readonly_boundary` |
| ACL-11 | `tests/test_auth_permissions.py::test_acl11_login_rate_limit` |
| ACL-12 | `tests/test_parent_public.py::test_acl12_feedback_length_status_and_plain_text` |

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
| FUNC-10 | `tests/test_parent_public.py::test_feedback_upsert_func10`、`tests/test_class_overview.py::test_overview_counts_distribution_and_priority` |

## 其他补充覆盖（parent-tasks）

- 家长任务创建权限（跨班/管理员 403、未认证 401、未确认/归档 409）、token 哈希与版本绑定、过期时间：`tests/test_parent_tasks.py`
- 任务列表字段无 token、撤销幂等与审计：`tests/test_parent_tasks.py`
- 家长匿名白名单、活动归档后快照仍可查看、反馈 upsert、≤300 字、纯文本保存、统一 404：`tests/test_parent_public.py`
- 家长公开接口限流（可配置 429）：`tests/test_parent_public.py::test_parent_public_rate_limit`
- token 不在日志/审计/错误响应、请求日志路径脱敏、数据库仅存哈希：`tests/test_parent_public.py::test_token_not_in_logs_audit_or_errors`
- 班级汇总权限、计数、六桶分布优先级与总和不变式、最近反馈排序/上限/字段白名单、无排名/儿童信息、只读不写审计：`tests/test_class_overview.py`
- token 生成/哈希/状态派生/日志路径脱敏单元测试与家长限流配置校验：`tests/test_parent_unit.py`、`tests/test_config_platform.py`

## 其他补充覆盖（foundation）

- 启动配置 fail-fast、深配置缺 key 拒绝：`tests/test_config_platform.py`
- 10 张表（含 `resources`）、无 `children`、唯一约束/审计列/资源表 CHECK 约束：`tests/test_config_platform.py::test_database_schema_tables_and_constraints`
- seed 幂等 / reset：`tests/test_config_platform.py::test_seed_idempotent_reset_and_no_children`
- 只读请求不写审计、日志脱敏、request_id/错误封装、请求体大小限制、health、body 限制：`tests/test_config_platform.py`
- 内容包 12 模板矩阵、指南元数据、确定性检索、fail-fast：`tests/test_content_matrix.py`
- 全部 12 个模板通过安全审核：`tests/test_safety_rules.py::test_all_12_templates_pass_safety_review`
- 活动列表/详情权限与分页、PATCH 版本/warnings 重置/受保护字段、归档、审计匿名边界：`tests/test_workflow.py`


## 管理端只读与双轨评测（PRD M7 / §9）

- 管理员只读权限边界（未认证 401 / 教师 403 / 管理员 200，5 个只读端点）：`tests/test_admin.py::test_admin_endpoints_permissions`
- 管理端 overview 计数、最近安全阻断、跨园隔离：`tests/test_admin.py::test_admin_overview_counts_recent_blocks_and_org_isolation`
- 审计日志 action/resource_type/时间过滤、分页、非法参数、跨园隔离：`tests/test_admin.py::test_admin_audit_logs_filters_pagination_time_and_isolation`
- 安全规则摘要与内容来源列表：`tests/test_admin.py::test_admin_safety_rules_and_content_sources`
- 快跑层 26 条确定性用例通过并生成报告、失败检测：`tests/test_evals.py::test_fast_evaluation_passes_and_writes_report`、`test_fast_evaluation_failure_reported`；基线报告 `evals/reports/fast-*.json`
- 慢跑层 mock 报告结构与 provider 不可用 skipped：`tests/test_evals.py::test_slow_evaluation_with_mock_provider`、`test_slow_evaluation_provider_unavailable_skipped`
- 管理员 eval-runs 排序/20 条上限/损坏文件跳过/空目录/权限：`tests/test_evals.py::test_admin_eval_runs_endpoint_order_limit_skip_invalid`
- 报告目录配置：`tests/test_evals.py::test_evals_reports_dir_config`


## 前端与静态托管（PRD §10 / Architecture §10）

- 前端工程构建（React 18 + Vite + TS + Ant Design 5 + React Router 6）：`frontend/package.json`、`src/`；`npm run build`（`tsc --noEmit && vite build`）通过生成 `frontend/dist`
- 三端页面与交互（登录、教师活动列表/生成/保存、活动详情编辑/确认/归档/家长任务、班级匿名汇总、家长 `/p/:token`、管理员只读 `/admin`、管理员资源库 `/admin/resources`）：`frontend/src/pages/` 与 `src/api/`
- FastAPI 静态托管与 SPA fallback、assets 类型、未知 API JSON、路径穿越防护、无 dist 场景：`backend/tests/test_frontend_hosting.py`（4 个测试，覆盖 `/admin/resources` fallback）
- 前端 HTTP 冒烟：uvicorn + 构建产物验证 `/`、`/login`、`/teacher/activities`、`/p/demo-token`、`/admin`、`/admin/resources` 返回 index 且 `/assets/*.js` 正常加载
- 前端安全：源码无 `dangerouslySetInnerHTML` / `innerHTML`；JWT 仅 localStorage；不持久化家长 token


## 真实 DeepSeek Provider（PRD §7.3 / §6.5）

- OpenAI-compatible 请求构造（URL/Authorization/model/messages/JSON 用户数据/repair_errors/response_format/max_tokens）：`tests/test_deepseek_provider.py::test_request_construction_headers_messages_repair_and_response`、`test_json_mode_false_and_custom_max_tokens`
- 响应解析与 ```json 围栏清理：`test_request_construction_headers_messages_repair_and_response`、`test_strip_json_code_fence`
- 超时/HTTP 错误/非法响应体/缺 content 错误映射与不泄露密钥/响应体：`test_provider_timeout_and_error_mapping`、`test_api_deepseek_timeout_and_unavailable_mapping`
- 配置（LLM_MAX_OUTPUT_TOKENS/LLM_JSON_MODE、deepseek 必填项）：`test_deepseek_config_fields_and_validation`、`tests/test_config_platform.py`
- API 集成生成成功且响应/日志不含 dummy key 与完整 prompt：`test_api_integration_deepseek_success_no_secret_leak`
- 修复重试透传 repair_errors：`test_api_repair_retry_with_deepseek_provider`
- 探针摘要/不含 key/prompt、非 deepseek 退出码：`test_probe_summary_and_cli`
- 慢跑层接入真实 DeepSeekProvider（mock transport）：`test_slow_evaluation_with_deepseek_provider`；真实 DeepSeek V4 Pro 慢跑报告 `evals/reports/slow-20261230T093242519818Z.json`（20/20 用例完成无执行错误，59/60 候选 passed、1 blocked〔R-09 SR-03〕，含完整候选内容与 rubric 元数据；human_scores 待人工评审）
- **真实联网验证（2026-12-30，本地 key 不提交）**：API model id 为 `deepseek-v4-pro`；`scripts.deepseek_probe` `json_ok=true`（约 19s，completion 1252/含 reasoning 1099）；真实 `POST /api/activities/generate` 返回 3 个 passed 候选（约 36.7s，`repair_count=0`）；真实 provider 下 18 步 `scripts.demo_flow` 通过。因 reasoning tokens 调整默认 `LLM_MAX_OUTPUT_TOKENS=8192`、`LLM_TIMEOUT_SECONDS=120`（`tests/test_deepseek_provider.py`/`test_deploy_config.py` 同步断言）。


## 部署配置与演示材料

- 静态校验 Dockerfile 多阶段/路径/非 root/healthcheck/无密钥、`.dockerignore` 排除项、docker-compose 单服务/端口/volume/env：`tests/test_deploy_config.py`
- 端到端演示脚本 `scripts.demo_flow`：本地 uvicorn + 构建前端 + `.env`(mock) 实机冒烟通过 **18 个步骤**（新增资源库 create→update→review→export→archive），输出含 `resource_id/resource_status/resource_version`，无密码/JWT/家长 token/资源正文
- 演示 runbook、已验证事实、未验证/禁止宣称清单、简历 bullet 草稿：`docs/Resume-Demo-v0.1.md`
- 浏览器 E2E 与截图（2026-12-29）：本地 mock 服务 Chromium/In-app Browser 验证管理员登录/`/admin`/`/admin/resources` 新建-编辑-审核-归档-含归档搜索-导出提示、教师登录/生成 3 候选/活动详情/班级汇总、家长匿名页；7 张脱敏截图存于 `docs/screenshots/`，记录见 `docs/Resume-Demo-v0.1.md` §7
- **未执行/未覆盖**：本机无 Docker CLI，未实际 `docker build/run`；慢跑层人工 rubric 未执行（真实模型报告由 `evals.runner --layer slow` 生成）；浏览器 E2E 未覆盖 Firefox/Safari、真实移动设备、资源库导入文件选择器与下载文件落盘校验

## 管理员资源库（ADR-0005 / PRD M7、§5.2、§6.4、§14）

- 权限与网关统一错误：未认证 401 / 教师 403 / 管理员 200；跨组织 404 `RESOURCE_NOT_FOUND`；错误 envelope + request_id：`tests/test_admin_resources.py::test_resource_permissions_org_isolation_and_gateway_errors`
- 创建校验（类别/正文/URL/tags 限制）、强制 draft v1、`resource.create` 审计且不含正文：`tests/test_admin_resources.py::test_create_resource_validation_and_audit`
- 列表搜索/类别/年龄/主题/状态/归档筛选、分页排序、默认排除归档、读操作不写审计：`tests/test_admin_resources.py::test_list_search_filter_pagination_archived_and_no_audit`
- 详情/编辑版本+1 重置 draft/review/archive 状态机、409 不可变、重复归档/非草稿审核冲突、审计：`tests/test_admin_resources.py::test_update_version_reset_review_archive_and_immutability`
- 导出/导入往返、非法全有或全无（零写入）、≤100 项、忽略内部字段、`resource.import` 审计：`tests/test_admin_resources.py::test_export_import_roundtrip_validation_and_audit`
- 网关写限流（低阈值 429 `RATE_LIMITED`）且读接口不受影响：`tests/test_admin_resources.py::test_resource_write_rate_limit_via_gateway`
- 只读边界与单一真源：`content/` 文件、`safety_rules.yaml`、已确认活动、家长反馈、账号不被资源 API 修改；既有 `/api/admin/*` 只读契约不变；mock 生成不受影响：`tests/test_admin_resources.py::test_readonly_boundaries_and_content_isolation`
- 数据库/seed：10 张表含 `resources` 与 CHECK 约束、`seed --reset` 清理资源：`tests/test_config_platform.py`
- 前端静态托管 `/admin/resources` SPA fallback：`tests/test_frontend_hosting.py`
- 前端资源库页面（搜索筛选、表格、新建/编辑 Modal、审核/归档、导出下载、导入文件/粘贴 JSON、只读提示、无 `dangerouslySetInnerHTML`）：`frontend/src/pages/admin/AdminResourcesPage.tsx`、`npm run build` 通过

## 未覆盖与归属

- **真实 DeepSeek API 联网验证**：已完成本地探针、单次生成、18 步 demo_flow 与慢跑 20 用例报告（2026-12-30）；长期稳定性/并发/限流压力与系统化成本统计未验证
- **资源库暂不接入生成检索、不提供物理删除/取消归档/版本历史表**（资源库管理端存储与页面已实现；后续接入需另立 ADR/变更）
- **Docker 镜像实际构建/运行**（本机无 Docker；配置已提供并静态测试）→ 需具备 Docker 的环境验证（见 `docs/Resume-Demo-v0.1.md`）
- **浏览器 E2E 与截图**：本地 Chromium 核心页面已完成并保存截图；跨浏览器、真实移动设备、资源库导入文件选择器与下载文件落盘校验未覆盖
- **慢跑层人工 rubric 结论** → 真实模型报告已生成（`human_scores=null`），需人工按 rubric 评审
- **PRD §6.3 的 410→404 冲突**已在本变更同步修正（C-01）
- **PRD gap 清单中其余非阻塞 gap** 保持原状态，见 `docs/Add-P0-Foundation-Gap-List-v0.1.md`

## 受控工具层与内容质量评测（add-content-eval-and-tools）

- 工具注册/白名单/拒绝未知工具：`tests/test_agent_tools.py::test_tool_registry_whitelist_and_tool_contracts`
- 固定流程调用顺序、`meta.tool_calls` 9 次工具摘要且不泄露参数/notes：`tests/test_agent_tools.py::test_generation_meta_records_tool_calls`
- rubric 默认 5 维/阈值、非法配置（重复 key/缺维度/越界阈值）拒绝：`tests/test_content_evaluation.py::test_load_rubric_and_invalid_config`
- 评分表模板与未评分汇总不伪造通过：`tests/test_content_evaluation.py::test_score_template_and_unscored_summary`
- 合并写入 `human_scores` / `human_score_summary` 与阈值通过/失败判定：`tests/test_content_evaluation.py::test_apply_scores_merges_and_applies_thresholds`
- 缺项/多余 case/越界/布尔/未知 rubric/空 rater/错误 report/未知字段/notes 超长拒绝：`tests/test_content_evaluation.py::test_merge_rejects_incomplete_or_invalid_scores`
- CLI `template`/`merge` 与非法输入不落盘：`tests/test_content_evaluation.py::test_rubric_cli_template_and_merge`
- 慢跑报告完整候选字段 + `rubric_version`/`human_score_summary`（未评分）：`tests/test_evals.py::test_slow_evaluation_with_mock_provider`
- 真实 DeepSeek 工具化生成（2026-12-30）：单次生成 30.33s、3 候选 passed、`meta.tool_calls` 9 次（3 检索/3 校验/3 安全审核）全部 `ok`；真实慢跑报告保留完整候选与 rubric 元数据（`human_scores=null`）

## 运行结果（2026-12-30）

- 命令：`cd backend && .venv\Scripts\python -m pytest -q`
- 结果：**168 passed**（161 + 工具层/内容评测新增 7 项）
