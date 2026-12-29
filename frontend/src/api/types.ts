export type Role = "teacher" | "admin";
export type AgeBand = "3-4" | "4-5" | "5-6";
export type ActivityStatus = "draft" | "approved" | "archived";
export type FeedbackStatus = "done" | "partial" | "not_done";
export type DerivedTaskStatus = "active" | "expired" | "revoked";

export interface User {
  id: string;
  username: string;
  display_name: string;
  role: Role;
  org_id: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ClassOut {
  id: string;
  org_id: string;
  name: string;
  age_band: AgeBand;
  teacher_id: string;
  created_at: string;
}

export interface ClassesResponse {
  classes: ClassOut[];
}

export interface RuleHit {
  rule_id: string;
  message: string;
}

export interface SafetyReview {
  status: "passed" | "blocked";
  warnings: RuleHit[];
  blocked_rules: RuleHit[];
  engine_version: string;
}

export interface Candidate {
  title: string;
  age_band: AgeBand;
  domain: string;
  duration_minutes: number;
  requires_adult: boolean;
  materials: string[];
  steps: string[];
  safety_notes: string[];
  observation_indicators: string[];
  home_extension: string;
  sources: string[];
  safety_review: SafetyReview;
}

export interface GenerateMeta {
  provider: string;
  model: string;
  prompt_version: string;
  latency_ms: number;
  repair_count: number;
  mock: boolean;
}

export interface GenerateResponse {
  candidates: Candidate[];
  meta: GenerateMeta;
}

export interface ActivityContent {
  title: string;
  age_band: AgeBand;
  domain: string;
  duration_minutes: number;
  requires_adult: boolean;
  materials: string[];
  steps: string[];
  safety_notes: string[];
  observation_indicators: string[];
  home_extension: string;
  sources: string[];
}

export interface ActivityVersion {
  id: string;
  activity_id: string;
  version_no: number;
  content: ActivityContent;
  generation_meta: Record<string, unknown>;
  created_by: string;
  created_at: string;
}

export interface ActivitySafetyReview {
  id: string;
  activity_version_id: string;
  status: "passed" | "blocked";
  warnings: RuleHit[];
  blocked_rules: RuleHit[];
  engine_version: string;
  warnings_acknowledged: boolean;
  created_by: string;
  created_at: string;
}

export interface ActivitySummary {
  id: string;
  org_id: string;
  class_id: string;
  teacher_id: string;
  title: string;
  age_band: AgeBand;
  theme: string;
  status: ActivityStatus;
  current_version_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ActivityDetail extends ActivitySummary {
  approved_by: string | null;
  approved_at: string | null;
  archived_by: string | null;
  archived_at: string | null;
  current_version: ActivityVersion | null;
  latest_safety_review: ActivitySafetyReview | null;
  parent_task_count: number;
}

export interface ActivityListResponse {
  items: ActivitySummary[];
  page: number;
  page_size: number;
  total: number;
}

export interface ActivityUpdatePayload {
  title?: string;
  domain?: string;
  duration_minutes?: number;
  materials?: string[];
  steps?: string[];
  safety_notes?: string[];
  observation_indicators?: string[];
  home_extension?: string;
  requires_adult?: boolean;
}

export interface ParentTaskFeedback {
  status: FeedbackStatus;
  feedback_text: string | null;
  created_at: string;
}

export interface ParentTask {
  id: string;
  activity_id: string;
  activity_version_id: string;
  status: DerivedTaskStatus;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
  feedback: ParentTaskFeedback | null;
}

export interface ParentTaskListResponse {
  tasks: ParentTask[];
}

export interface ParentTaskCreateResponse {
  task_id: string;
  url: string;
  expires_at: string;
}

export interface RevokeParentTaskResponse {
  task_id: string;
  status: "revoked";
  revoked_at: string;
}

export interface ParentPublicTask {
  title: string;
  age_band: AgeBand;
  home_extension: string;
  materials: string[];
  safety_notes: string[];
  feedback_status: FeedbackStatus | null;
  feedback_text: string | null;
}

export interface ParentFeedbackResponse {
  status: FeedbackStatus;
  feedback_text: string | null;
}

export interface TaskStatusDistribution {
  not_viewed: number;
  done: number;
  partial: number;
  not_done: number;
  expired: number;
  revoked: number;
}

export interface RecentFeedbackItem {
  activity_id: string;
  activity_title: string;
  task_id: string;
  status: FeedbackStatus;
  feedback_text: string | null;
  created_at: string;
}

export interface ClassOverview {
  class_id: string;
  activity_count: number;
  approved_activity_count: number;
  parent_task_count: number;
  task_status_distribution: TaskStatusDistribution;
  recent_feedback: RecentFeedbackItem[];
}

export interface AdminCounts {
  classes: number;
  teachers: number;
  activities: number;
  approved_activities: number;
  parent_tasks: number;
  feedbacks: number;
}

export interface RecentSafetyBlock {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface AdminOverview {
  org_id: string;
  counts: AdminCounts;
  recent_safety_blocks: RecentSafetyBlock[];
}

export interface AuditLogItem {
  id: string;
  org_id: string;
  actor_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface AuditLogListResponse {
  items: AuditLogItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface RuleSummary {
  id: string;
  name: string;
  message: string;
}

export interface AgeBandGate {
  min_steps: number;
  max_steps: number;
  min_minutes: number;
  max_minutes: number;
}

export interface SafetyRulesSummary {
  engine_version: string;
  hard_blocks: RuleSummary[];
  warnings: RuleSummary[];
  content_redlines: RuleSummary[];
  age_gate: {
    global_blocked_keywords: string[];
    bands: Record<string, AgeBandGate>;
  };
}

export interface TemplateSource {
  source_id: string;
  id: string;
  title: string;
  theme: string;
  age_band: AgeBand;
  domain: string;
  duration_minutes: number;
  status: string;
  version: number;
  safety_rule_refs: string[];
  source_ids: string[];
}

export interface GuidelineSource {
  source_id: string;
  id: string;
  title: string;
  issuer: string;
  year: number;
  document_no: string;
  tags: string[];
  url: string;
  license_note: string;
}

export interface ContentSources {
  content_version: string;
  templates: TemplateSource[];
  guidelines: GuidelineSource[];
}

export interface EvalReportSummary {
  total?: number;
  passed?: number;
  failed?: number;
  skipped?: number;
  [key: string]: unknown;
}

export interface EvalReport {
  name: string;
  report_version: number | null;
  layer: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  provider: string | null;
  model: string | null;
  engine_version: string | null;
  content_version: string | null;
  summary: EvalReportSummary;
  cases: Array<Record<string, unknown>>;
}

export interface EvalRunsResponse {
  reports: EvalReport[];
}


export type ResourceCategory =
  | "guideline_excerpt"
  | "activity_template"
  | "reference";
export type ResourceStatus = "draft" | "reviewed" | "archived";

export interface ResourceItem {
  id: string;
  org_id: string;
  category: ResourceCategory;
  title: string;
  summary: string | null;
  body: string | null;
  url: string | null;
  age_band: AgeBand | null;
  theme: string | null;
  tags: string[];
  source_note: string | null;
  status: ResourceStatus;
  version: number;
  created_by: string;
  updated_by: string;
  created_at: string;
  updated_at: string;
  archived_at: string | null;
}

export interface ResourceListParams {
  q?: string;
  category?: string;
  age_band?: string;
  theme?: string;
  status?: string;
  include_archived?: boolean;
  page?: number;
  page_size?: number;
}

export interface ResourceListResponse {
  items: ResourceItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface ResourcePayload {
  category: ResourceCategory;
  title: string;
  summary?: string | null;
  body?: string | null;
  url?: string | null;
  age_band?: AgeBand | null;
  theme?: string | null;
  tags?: string[];
  source_note?: string | null;
}

export type ResourceUpdatePayload = Partial<ResourcePayload>;

export interface ResourceExportPayload {
  format_version: number;
  exported_at?: string;
  resources: Array<Record<string, unknown>>;
}

export interface ResourceImportResponse {
  imported: number;
  resource_ids: string[];
}
