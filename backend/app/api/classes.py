from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gateway.deps import get_current_user, get_db, require_teacher_or_admin
from app.gateway.errors import AppError
from app.models.db import Classroom, User
from app.schemas.auth import ClassOut, ClassesResponse
from app.schemas.parent import ClassOverviewResponse
from app.services.class_overview_service import get_class_overview

router = APIRouter(prefix="/classes", tags=["classes"])


@router.get("", response_model=ClassesResponse)
def list_classes(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassesResponse:
    if user.role == "teacher":
        stmt = select(Classroom).where(Classroom.teacher_id == user.id)
    elif user.role == "admin":
        stmt = select(Classroom).where(Classroom.org_id == user.org_id)
    else:
        raise AppError("FORBIDDEN", "无权访问班级", status_code=403)
    rows = db.scalars(stmt.order_by(Classroom.id)).all()
    return ClassesResponse(
        classes=[
            ClassOut(
                id=row.id,
                org_id=row.org_id,
                name=row.name,
                age_band=row.age_band,  # type: ignore[arg-type]
                teacher_id=row.teacher_id,
                created_at=row.created_at,
            )
            for row in rows
        ]
    )


@router.get("/{class_id}/overview", response_model=ClassOverviewResponse)
def class_overview(
    class_id: str,
    user: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_class_overview(db, user=user, class_id=class_id)
