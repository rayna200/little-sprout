from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AgeBand = Literal["3-4", "4-5", "5-6"]
Domain = Literal["科学", "健康", "语言", "社会", "艺术"]
ActivityStatus = Literal["draft", "approved", "archived"]
ReviewStatus = Literal["passed", "blocked"]


class RuleHit(BaseModel):
    rule_id: str
    message: str


class SafetyReviewOut(BaseModel):
    status: ReviewStatus
    warnings: list[RuleHit] = Field(default_factory=list)
    blocked_rules: list[RuleHit] = Field(default_factory=list)
    engine_version: str


_HTML_PATTERN = re.compile(r"<\s*/?\s*[A-Za-z!][^>]*>")


def _reject_html(field_name: str, value: Any) -> None:
    if isinstance(value, str):
        if _HTML_PATTERN.search(value):
            raise ValueError(f"{field_name} 不允许包含 HTML/脚本内容")
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _reject_html(f"{field_name}[{idx}]", item)


class ActivityContentIn(BaseModel):
    """Pydantic schema for the P0 activity content JSON (PRD §5.3)."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(min_length=1, max_length=40)
    age_band: AgeBand
    domain: Domain
    duration_minutes: int = Field(ge=5, le=30)
    requires_adult: bool
    materials: list[str] = Field(min_length=1, max_length=8)
    steps: list[str] = Field(min_length=1, max_length=6)
    safety_notes: list[str] = Field(min_length=1)
    observation_indicators: list[str] = Field(min_length=1, max_length=4)
    home_extension: str = Field(max_length=200)
    sources: list[str] = Field(min_length=1)

    @field_validator("requires_adult")
    @classmethod
    def _requires_adult_true(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("requires_adult 必须为 true")
        return value

    @field_validator("materials")
    @classmethod
    def _validate_materials(cls, value: list[str]) -> list[str]:
        for idx, item in enumerate(value):
            if not item.strip() or len(item) > 40:
                raise ValueError(f"materials[{idx}] 须非空且不超过 40 字")
        return value

    @field_validator("steps")
    @classmethod
    def _validate_steps(cls, value: list[str]) -> list[str]:
        for idx, item in enumerate(value):
            if not item.strip() or len(item) > 80:
                raise ValueError(f"steps[{idx}] 须非空且不超过 80 字")
        return value

    @field_validator("safety_notes", "observation_indicators", "sources")
    @classmethod
    def _validate_non_empty_items(cls, value: list[str]) -> list[str]:
        for idx, item in enumerate(value):
            if not item.strip():
                raise ValueError(f"第 {idx + 1} 项不能为空")
        return value

    @model_validator(mode="after")
    def _validate_no_html(self) -> "ActivityContentIn":
        for field_name in (
            "title",
            "materials",
            "steps",
            "safety_notes",
            "observation_indicators",
            "home_extension",
            "sources",
        ):
            _reject_html(field_name, getattr(self, field_name))
        return self


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_id: str = Field(min_length=1, max_length=100)
    theme: str = Field(min_length=1, max_length=50)
    materials: list[str] = Field(min_length=1, max_length=8)
    duration_minutes: int | None = Field(default=None, ge=5, le=30)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("materials")
    @classmethod
    def _validate_materials(cls, value: list[str]) -> list[str]:
        for idx, item in enumerate(value):
            if not item.strip() or len(item) > 40:
                raise ValueError(f"materials[{idx}] 须非空且不超过 40 字")
        return value


class GenerateToolCall(BaseModel):
    name: str
    status: str
    latency_ms: int


class GenerateMeta(BaseModel):
    provider: str
    model: str
    prompt_version: str
    latency_ms: int
    repair_count: int
    mock: bool
    tool_calls: list[GenerateToolCall] = Field(default_factory=list)


class GenerateCandidateOut(BaseModel):
    title: str
    age_band: AgeBand
    domain: Domain
    duration_minutes: int
    requires_adult: bool
    materials: list[str]
    steps: list[str]
    safety_notes: list[str]
    observation_indicators: list[str]
    home_extension: str
    sources: list[str]
    safety_review: SafetyReviewOut


class GenerateResponse(BaseModel):
    candidates: list[GenerateCandidateOut]
    meta: GenerateMeta


class SaveActivityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    class_id: str = Field(min_length=1, max_length=100)
    theme: str = Field(min_length=1, max_length=50)
    candidate: dict[str, Any]


class ActivityUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    domain: Domain | None = None
    duration_minutes: int | None = None
    materials: list[str] | None = None
    steps: list[str] | None = None
    safety_notes: list[str] | None = None
    observation_indicators: list[str] | None = None
    home_extension: str | None = None
    requires_adult: bool | None = None


class ApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    warnings_acknowledged: bool = False


class ActivityVersionOut(BaseModel):
    id: str
    activity_id: str
    version_no: int
    content: dict[str, Any]
    generation_meta: dict[str, Any]
    created_by: str
    created_at: str


class ActivitySafetyReviewOut(BaseModel):
    id: str
    activity_version_id: str
    status: ReviewStatus
    warnings: list[RuleHit]
    blocked_rules: list[RuleHit]
    engine_version: str
    warnings_acknowledged: bool
    created_by: str
    created_at: str


class ActivityDetailOut(BaseModel):
    id: str
    org_id: str
    class_id: str
    teacher_id: str
    title: str
    age_band: AgeBand
    theme: str
    status: ActivityStatus
    current_version_id: str | None
    created_at: str
    updated_at: str
    approved_by: str | None
    approved_at: str | None
    archived_by: str | None
    archived_at: str | None
    current_version: ActivityVersionOut | None
    latest_safety_review: ActivitySafetyReviewOut | None
    parent_task_count: int


class ActivitySummaryOut(BaseModel):
    id: str
    org_id: str
    class_id: str
    teacher_id: str
    title: str
    age_band: AgeBand
    theme: str
    status: ActivityStatus
    current_version_id: str | None
    created_at: str
    updated_at: str


class ActivityListResponse(BaseModel):
    items: list[ActivitySummaryOut]
    page: int
    page_size: int
    total: int
