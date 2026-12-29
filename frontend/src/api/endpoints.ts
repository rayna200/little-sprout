import { apiRequest } from "./client";
import type {
  ActivityDetail,
  ActivityListResponse,
  ActivityUpdatePayload,
  AdminOverview,
  AuditLogListResponse,
  ClassesResponse,
  ClassOverview,
  ContentSources,
  EvalRunsResponse,
  GenerateResponse,
  LoginResponse,
  ParentFeedbackResponse,
  ParentPublicTask,
  ParentTaskCreateResponse,
  ParentTaskListResponse,
  ResourceExportPayload,
  ResourceImportResponse,
  ResourceItem,
  ResourceListParams,
  ResourceListResponse,
  ResourcePayload,
  ResourceUpdatePayload,
  RevokeParentTaskResponse,
  SafetyRulesSummary,
  User,
} from "./types";

function queryString(
  params: Record<string, string | number | boolean | undefined>,
): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== "") search.set(key, String(value));
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const api = {
  login(username: string, password: string) {
    return apiRequest<LoginResponse>("/api/auth/login", {
      method: "POST",
      body: { username, password },
      auth: false,
    });
  },
  me() {
    return apiRequest<User>("/api/auth/me");
  },
  listClasses() {
    return apiRequest<ClassesResponse>("/api/classes");
  },
  listActivities(params: {
    class_id?: string;
    status?: string;
    theme?: string;
    page?: number;
    page_size?: number;
  } = {}) {
    return apiRequest<ActivityListResponse>(
      `/api/activities${queryString(params)}`,
    );
  },
  generateActivity(body: {
    class_id: string;
    theme: string;
    materials: string[];
    duration_minutes?: number;
    notes?: string;
  }) {
    return apiRequest<GenerateResponse>("/api/activities/generate", {
      method: "POST",
      body,
    });
  },
  saveActivity(body: {
    class_id: string;
    theme: string;
    candidate: unknown;
  }) {
    return apiRequest<ActivityDetail>("/api/activities", {
      method: "POST",
      body,
    });
  },
  getActivity(id: string) {
    return apiRequest<ActivityDetail>(`/api/activities/${encodeURIComponent(id)}`);
  },
  updateActivity(id: string, body: ActivityUpdatePayload) {
    return apiRequest<ActivityDetail>(
      `/api/activities/${encodeURIComponent(id)}`,
      { method: "PATCH", body },
    );
  },
  approveActivity(id: string, warningsAcknowledged: boolean) {
    return apiRequest<ActivityDetail>(
      `/api/activities/${encodeURIComponent(id)}/approve`,
      {
        method: "POST",
        body: { warnings_acknowledged: warningsAcknowledged },
      },
    );
  },
  archiveActivity(id: string) {
    return apiRequest<ActivityDetail>(
      `/api/activities/${encodeURIComponent(id)}/archive`,
      { method: "POST" },
    );
  },
  createParentTask(activityId: string) {
    return apiRequest<ParentTaskCreateResponse>(
      `/api/activities/${encodeURIComponent(activityId)}/parent-tasks`,
      { method: "POST" },
    );
  },
  listParentTasks(activityId: string) {
    return apiRequest<ParentTaskListResponse>(
      `/api/activities/${encodeURIComponent(activityId)}/parent-tasks`,
    );
  },
  revokeParentTask(taskId: string) {
    return apiRequest<RevokeParentTaskResponse>(
      `/api/parent-tasks/${encodeURIComponent(taskId)}`,
      { method: "DELETE" },
    );
  },
  classOverview(classId: string) {
    return apiRequest<ClassOverview>(
      `/api/classes/${encodeURIComponent(classId)}/overview`,
    );
  },
  getParentTask(token: string) {
    return apiRequest<ParentPublicTask>(
      `/api/parent/tasks/${encodeURIComponent(token)}`,
      { auth: false },
    );
  },
  submitParentFeedback(
    token: string,
    body: { status: "done" | "partial" | "not_done"; feedback_text?: string | null },
  ) {
    return apiRequest<ParentFeedbackResponse>(
      `/api/parent/tasks/${encodeURIComponent(token)}/feedback`,
      { method: "POST", body, auth: false },
    );
  },
  adminOverview() {
    return apiRequest<AdminOverview>("/api/admin/overview");
  },
  adminAuditLogs(params: {
    action?: string;
    resource_type?: string;
    page?: number;
    page_size?: number;
  } = {}) {
    return apiRequest<AuditLogListResponse>(
      `/api/admin/audit-logs${queryString(params)}`,
    );
  },
  adminSafetyRules() {
    return apiRequest<SafetyRulesSummary>("/api/admin/safety-rules");
  },
  adminContentSources() {
    return apiRequest<ContentSources>("/api/admin/content-sources");
  },
  adminEvalRuns() {
    return apiRequest<EvalRunsResponse>("/api/admin/eval-runs");
  },
  listAdminResources(params: ResourceListParams = {}) {
    return apiRequest<ResourceListResponse>(
      `/api/admin/resources${queryString({ ...params })}`,
    );
  },
  getAdminResource(id: string) {
    return apiRequest<ResourceItem>(
      `/api/admin/resources/${encodeURIComponent(id)}`,
    );
  },
  createAdminResource(body: ResourcePayload) {
    return apiRequest<ResourceItem>("/api/admin/resources", {
      method: "POST",
      body,
    });
  },
  updateAdminResource(id: string, body: ResourceUpdatePayload) {
    return apiRequest<ResourceItem>(
      `/api/admin/resources/${encodeURIComponent(id)}`,
      { method: "PATCH", body },
    );
  },
  reviewAdminResource(id: string) {
    return apiRequest<ResourceItem>(
      `/api/admin/resources/${encodeURIComponent(id)}/review`,
      { method: "POST" },
    );
  },
  archiveAdminResource(id: string) {
    return apiRequest<ResourceItem>(
      `/api/admin/resources/${encodeURIComponent(id)}/archive`,
      { method: "POST" },
    );
  },
  exportAdminResources(includeArchived = false) {
    return apiRequest<ResourceExportPayload>(
      `/api/admin/resources/export${queryString({ include_archived: includeArchived })}`,
    );
  },
  importAdminResources(payload: ResourceExportPayload) {
    return apiRequest<ResourceImportResponse>("/api/admin/resources/import", {
      method: "POST",
      body: payload,
    });
  },
};
