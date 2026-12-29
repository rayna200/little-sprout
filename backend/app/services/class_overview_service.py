from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gateway.errors import AppError
from app.models.db import (
    Activity,
    Classroom,
    ParentFeedback,
    ParentTask,
    User,
)
from app.services.parent_task_service import derive_task_status


def get_class_overview(
    db: Session, *, user: User, class_id: str
) -> dict[str, Any]:
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise AppError("CLASS_NOT_FOUND", "班级不存在", status_code=404)
    if user.role == "teacher":
        if classroom.teacher_id != user.id:
            raise AppError("FORBIDDEN", "无权访问该班级", status_code=403)
    elif user.role == "admin":
        if classroom.org_id != user.org_id:
            raise AppError("FORBIDDEN", "无权访问该班级", status_code=403)
    else:
        raise AppError("FORBIDDEN", "无权访问该班级", status_code=403)

    activities = db.scalars(
        select(Activity).where(Activity.class_id == classroom.id)
    ).all()
    activity_count = len(activities)
    approved_activity_count = sum(
        1 for activity in activities if activity.status == "approved"
    )

    tasks = db.scalars(
        select(ParentTask)
        .join(Activity, ParentTask.activity_id == Activity.id)
        .where(Activity.class_id == classroom.id)
    ).all()
    feedbacks = db.scalars(
        select(ParentFeedback)
        .join(ParentTask, ParentFeedback.parent_task_id == ParentTask.id)
        .join(Activity, ParentTask.activity_id == Activity.id)
        .where(Activity.class_id == classroom.id)
    ).all()
    feedback_by_task = {fb.parent_task_id: fb for fb in feedbacks}

    distribution = {
        "not_viewed": 0,
        "done": 0,
        "partial": 0,
        "not_done": 0,
        "expired": 0,
        "revoked": 0,
    }
    now = datetime.now(timezone.utc)
    for task in tasks:
        status = derive_task_status(task, now)
        if status == "revoked":
            distribution["revoked"] += 1
        elif status == "expired":
            distribution["expired"] += 1
        else:
            feedback = feedback_by_task.get(task.id)
            if feedback is None:
                distribution["not_viewed"] += 1
            elif feedback.status in {"done", "partial", "not_done"}:
                distribution[feedback.status] += 1
            else:
                distribution["not_viewed"] += 1

    recent_rows = db.execute(
        select(ParentFeedback, Activity)
        .join(ParentTask, ParentFeedback.parent_task_id == ParentTask.id)
        .join(Activity, ParentTask.activity_id == Activity.id)
        .where(Activity.class_id == classroom.id)
        .order_by(ParentFeedback.created_at.desc(), ParentFeedback.id.desc())
        .limit(10)
    ).all()
    recent_feedback = [
        {
            "activity_id": activity.id,
            "activity_title": activity.title,
            "task_id": feedback.parent_task_id,
            "status": feedback.status,
            "feedback_text": feedback.feedback_text,
            "created_at": feedback.created_at,
        }
        for feedback, activity in recent_rows
    ]

    return {
        "class_id": classroom.id,
        "activity_count": activity_count,
        "approved_activity_count": approved_activity_count,
        "parent_task_count": len(tasks),
        "task_status_distribution": distribution,
        "recent_feedback": recent_feedback,
    }
