from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class AdminCounts(BaseModel):
    classes: int
    teachers: int
    activities: int
    approved_activities: int
    parent_tasks: int
    feedbacks: int


class RecentSafetyBlockOut(BaseModel):
    id: str
    action: str
    resource_type: str
    resource_id: str | None
    metadata: dict[str, Any]
    created_at: str


class AdminOverviewResponse(BaseModel):
    org_id: str
    counts: AdminCounts
    recent_safety_blocks: list[RecentSafetyBlockOut]


class AuditLogItem(BaseModel):
    id: str
    org_id: str
    actor_id: str | None
    action: str
    resource_type: str
    resource_id: str | None
    metadata: dict[str, Any]
    created_at: str


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    page: int
    page_size: int
    total: int


class RuleSummaryOut(BaseModel):
    id: str
    name: str
    message: str


class AgeGateBandOut(BaseModel):
    min_steps: int
    max_steps: int
    min_minutes: int
    max_minutes: int


class SafetyGateOut(BaseModel):
    global_blocked_keywords: list[str]
    bands: dict[str, AgeGateBandOut]


class SafetyRulesResponse(BaseModel):
    engine_version: str
    hard_blocks: list[RuleSummaryOut]
    warnings: list[RuleSummaryOut]
    content_redlines: list[RuleSummaryOut]
    age_gate: SafetyGateOut


class TemplateSourceOut(BaseModel):
    source_id: str
    id: str
    title: str
    theme: str
    age_band: str
    domain: str
    duration_minutes: int
    status: str
    version: int
    safety_rule_refs: list[str]
    source_ids: list[str]


class GuidelineSourceOut(BaseModel):
    source_id: str
    id: str
    title: str
    issuer: str
    year: int
    document_no: str
    tags: list[str]
    url: str
    license_note: str


class ContentSourcesResponse(BaseModel):
    content_version: str
    templates: list[TemplateSourceOut]
    guidelines: list[GuidelineSourceOut]


class EvalReportItem(BaseModel):
    name: str
    report_version: int | None = None
    layer: str
    status: str
    started_at: str | None = None
    finished_at: str | None = None
    provider: str | None = None
    model: str | None = None
    engine_version: str | None = None
    content_version: str | None = None
    summary: dict[str, Any]
    cases: list[dict[str, Any]]


class EvalRunsResponse(BaseModel):
    reports: list[EvalReportItem]
