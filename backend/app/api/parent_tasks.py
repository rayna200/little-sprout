from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.gateway.deps import get_db, get_settings, require_teacher
from app.core.config import Settings
from app.models.db import User
from app.schemas.parent import (
    ParentTaskCreateResponse,
    ParentTaskListResponse,
    RevokeParentTaskResponse,
)
from app.services import parent_task_service

router = APIRouter(tags=["parent-tasks"])


@router.post(
    "/activities/{activity_id}/parent-tasks",
    response_model=ParentTaskCreateResponse,
    status_code=201,
)
def create_parent_task(
    activity_id: str,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    return parent_task_service.create_parent_task(
        db, user=user, activity_id=activity_id, settings=settings
    )


@router.get(
    "/activities/{activity_id}/parent-tasks",
    response_model=ParentTaskListResponse,
)
def list_parent_tasks(
    activity_id: str,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return parent_task_service.list_activity_parent_tasks(
        db, user=user, activity_id=activity_id
    )


@router.delete("/parent-tasks/{task_id}", response_model=RevokeParentTaskResponse)
def revoke_parent_task(
    task_id: str,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return parent_task_service.revoke_parent_task(
        db, user=user, task_id=task_id
    )
