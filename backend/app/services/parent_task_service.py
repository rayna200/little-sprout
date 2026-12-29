from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import new_id, utc_now_iso
from app.gateway.errors import AppError
from app.core.security import generate_parent_token, hash_parent_token
from app.models.db import (
    Activity,
    ActivityVersion,
    Classroom,
    ParentFeedback,
    ParentTask,
    User,
)
from app.schemas.parent import ParentFeedbackRequest
from app.services.audit import record_audit


def parse_utc_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def derive_task_status(
    task: ParentTask, now: datetime | None = None
) -> str:
    if task.revoked_at is not None:
        return "revoked"
    current = now or datetime.now(timezone.utc)
    if parse_utc_datetime(task.expires_at) <= current:
        return "expired"
    return "active"


def _task_not_found() -> AppError:
    return AppError(
        "TASK_NOT_FOUND", "任务不存在或已失效", status_code=404, details={}
    )


def _teacher_activity(
    db: Session, user: User, activity_id: str
) -> tuple[Activity, Classroom]:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise AppError("ACTIVITY_NOT_FOUND", "活动不存在", status_code=404)
    classroom = db.get(Classroom, activity.class_id)
    if (
        classroom is None
        or classroom.teacher_id != user.id
        or activity.teacher_id != user.id
        or activity.org_id != user.org_id
    ):
        raise AppError("FORBIDDEN", "无权操作该活动", status_code=403)
    return activity, classroom


def create_parent_task(
    db: Session,
    *,
    user: User,
    activity_id: str,
    settings: Settings,
) -> dict[str, Any]:
    activity, _classroom = _teacher_activity(db, user, activity_id)
    if activity.status != "approved":
        raise AppError(
            "ACTIVITY_NOT_APPROVED",
            "活动未确认，不能创建家长任务",
            status_code=409,
        )
    if not activity.current_version_id:
        raise AppError(
            "ACTIVITY_NOT_APPROVED",
            "活动未确认，不能创建家长任务",
            status_code=409,
        )
    version = db.get(ActivityVersion, activity.current_version_id)
    if version is None:
        raise AppError(
            "ACTIVITY_NOT_APPROVED",
            "活动未确认，不能创建家长任务",
            status_code=409,
        )

    token = generate_parent_token()
    token_hash = hash_parent_token(token)
    created_at = utc_now_iso()
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=settings.parent_task_ttl_days)
    ).replace(microsecond=0).isoformat()
    task = ParentTask(
        id=new_id("ptask"),
        activity_id=activity.id,
        activity_version_id=version.id,
        token_hash=token_hash,
        expires_at=expires_at,
        revoked_at=None,
        created_by=user.id,
        created_at=created_at,
    )
    db.add(task)
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="parent_task.create",
        resource_type="parent_task",
        resource_id=task.id,
        metadata={
            "activity_id": activity.id,
            "activity_version_id": version.id,
            "expires_at": expires_at,
        },
    )
    db.commit()
    return {"task_id": task.id, "url": f"/p/{token}", "expires_at": expires_at}


def list_activity_parent_tasks(
    db: Session, *, user: User, activity_id: str
) -> dict[str, Any]:
    activity, _classroom = _teacher_activity(db, user, activity_id)
    rows = db.execute(
        select(ParentTask, ParentFeedback)
        .outerjoin(
            ParentFeedback, ParentFeedback.parent_task_id == ParentTask.id
        )
        .where(ParentTask.activity_id == activity.id)
        .order_by(ParentTask.created_at.desc(), ParentTask.id.desc())
    ).all()
    now = datetime.now(timezone.utc)
    tasks: list[dict[str, Any]] = []
    for task, feedback in rows:
        feedback_out = (
            {
                "status": feedback.status,
                "feedback_text": feedback.feedback_text,
                "created_at": feedback.created_at,
            }
            if feedback is not None
            else None
        )
        tasks.append(
            {
                "id": task.id,
                "activity_id": task.activity_id,
                "activity_version_id": task.activity_version_id,
                "status": derive_task_status(task, now),
                "expires_at": task.expires_at,
                "revoked_at": task.revoked_at,
                "created_at": task.created_at,
                "feedback": feedback_out,
            }
        )
    return {"tasks": tasks}


def revoke_parent_task(
    db: Session, *, user: User, task_id: str
) -> dict[str, Any]:
    task = db.get(ParentTask, task_id)
    if task is None:
        raise _task_not_found()
    activity = db.get(Activity, task.activity_id)
    if activity is None:
        raise _task_not_found()
    classroom = db.get(Classroom, activity.class_id)
    if (
        classroom is None
        or classroom.teacher_id != user.id
        or activity.teacher_id != user.id
        or activity.org_id != user.org_id
    ):
        raise AppError("FORBIDDEN", "无权操作该任务", status_code=403)
    if task.revoked_at is None:
        task.revoked_at = utc_now_iso()
        record_audit(
            db,
            org_id=user.org_id,
            actor_id=user.id,
            action="parent_task.revoke",
            resource_type="parent_task",
            resource_id=task.id,
            metadata={"activity_id": activity.id},
        )
        db.commit()
    return {
        "task_id": task.id,
        "status": "revoked",
        "revoked_at": task.revoked_at,
    }


def _active_task_by_token(db: Session, token: str) -> ParentTask:
    token_hash = hash_parent_token(token or "")
    task = db.scalar(
        select(ParentTask).where(ParentTask.token_hash == token_hash)
    )
    if task is None:
        raise _task_not_found()
    if derive_task_status(task) != "active":
        raise _task_not_found()
    return task


def get_parent_public_task(db: Session, *, token: str) -> dict[str, Any]:
    task = _active_task_by_token(db, token)
    version = db.get(ActivityVersion, task.activity_version_id)
    if version is None:
        raise _task_not_found()
    content = json.loads(version.content_json)
    feedback = db.scalar(
        select(ParentFeedback).where(
            ParentFeedback.parent_task_id == task.id
        )
    )
    return {
        "title": str(content.get("title", "")),
        "age_band": str(content.get("age_band", "")),
        "home_extension": str(content.get("home_extension", "")),
        "materials": list(content.get("materials", [])),
        "safety_notes": list(content.get("safety_notes", [])),
        "feedback_status": feedback.status if feedback is not None else None,
        "feedback_text": (
            feedback.feedback_text if feedback is not None else None
        ),
    }


def submit_parent_feedback(
    db: Session,
    *,
    token: str,
    payload: ParentFeedbackRequest,
) -> dict[str, Any]:
    task = _active_task_by_token(db, token)
    activity = db.get(Activity, task.activity_id)
    org_id = activity.org_id if activity is not None else ""
    feedback = db.scalar(
        select(ParentFeedback).where(
            ParentFeedback.parent_task_id == task.id
        )
    )
    now = utc_now_iso()
    if feedback is None:
        feedback = ParentFeedback(
            id=new_id("pfb"),
            parent_task_id=task.id,
            status=payload.status,
            feedback_text=payload.feedback_text,
            created_at=now,
        )
        db.add(feedback)
    else:
        feedback.status = payload.status
        feedback.feedback_text = payload.feedback_text
        feedback.created_at = now
    record_audit(
        db,
        org_id=org_id,
        actor_id=None,
        action="parent_feedback.submit",
        resource_type="parent_task",
        resource_id=task.id,
        metadata={
            "status": payload.status,
            "has_text": bool(payload.feedback_text),
        },
    )
    db.commit()
    return {"status": payload.status, "feedback_text": payload.feedback_text}
