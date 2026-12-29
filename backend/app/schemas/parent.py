from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FeedbackStatus = Literal["done", "partial", "not_done"]
DerivedTaskStatus = Literal["active", "expired", "revoked"]


class ParentTaskCreateResponse(BaseModel):
    task_id: str
    url: str
    expires_at: str


class ParentTaskFeedbackOut(BaseModel):
    status: FeedbackStatus
    feedback_text: str | None
    created_at: str


class ParentTaskOut(BaseModel):
    id: str
    activity_id: str
    activity_version_id: str
    status: DerivedTaskStatus
    expires_at: str
    revoked_at: str | None
    created_at: str
    feedback: ParentTaskFeedbackOut | None


class ParentTaskListResponse(BaseModel):
    tasks: list[ParentTaskOut]


class RevokeParentTaskResponse(BaseModel):
    task_id: str
    status: Literal["revoked"]
    revoked_at: str


class ParentTaskPublicOut(BaseModel):
    title: str
    age_band: str
    home_extension: str
    materials: list[str]
    safety_notes: list[str]
    feedback_status: FeedbackStatus | None
    feedback_text: str | None


class ParentFeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: FeedbackStatus
    feedback_text: str | None = Field(default=None, max_length=300)


class ParentFeedbackResponse(BaseModel):
    status: FeedbackStatus
    feedback_text: str | None


class TaskStatusDistribution(BaseModel):
    not_viewed: int = 0
    done: int = 0
    partial: int = 0
    not_done: int = 0
    expired: int = 0
    revoked: int = 0


class RecentFeedbackItem(BaseModel):
    activity_id: str
    activity_title: str
    task_id: str
    status: FeedbackStatus
    feedback_text: str | None
    created_at: str


class ClassOverviewResponse(BaseModel):
    class_id: str
    activity_count: int
    approved_activity_count: int
    parent_task_count: int
    task_status_distribution: TaskStatusDistribution
    recent_feedback: list[RecentFeedbackItem]
