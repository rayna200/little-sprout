from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.errors import AppError
from app.models.db import Classroom, User
from app.schemas.auth import ClassOut, ClassesResponse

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
