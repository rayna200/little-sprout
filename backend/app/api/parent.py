from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.gateway.deps import get_db
from app.gateway.errors import AppError
from app.schemas.parent import (
    ParentFeedbackRequest,
    ParentFeedbackResponse,
    ParentTaskPublicOut,
)
from app.services import parent_task_service

router = APIRouter(prefix="/parent", tags=["parent-public"])


def _parent_rate_limit(request: Request) -> None:
    limiter = request.app.state.parent_rate_limiter
    host = request.client.host if request.client else "unknown"
    if not limiter.allow(host):
        raise AppError(
            "RATE_LIMITED", "请求过于频繁，请稍后再试", status_code=429
        )


@router.get(
    "/tasks/{token}",
    response_model=ParentTaskPublicOut,
    dependencies=[Depends(_parent_rate_limit)],
)
def get_parent_task(
    token: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return parent_task_service.get_parent_public_task(db, token=token)


@router.post(
    "/tasks/{token}/feedback",
    response_model=ParentFeedbackResponse,
    dependencies=[Depends(_parent_rate_limit)],
)
def submit_feedback(
    token: str,
    payload: ParentFeedbackRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return parent_task_service.submit_parent_feedback(
        db, token=token, payload=payload
    )
