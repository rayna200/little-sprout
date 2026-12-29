from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.gateway.deps import (
    get_content_pack,
    get_db,
    require_teacher,
    require_teacher_or_admin,
)
from app.gateway.errors import AppError
from app.models.db import Classroom, User
from app.schemas.activity import (
    ActivityDetailOut,
    ActivityListResponse,
    ActivityUpdateRequest,
    ApproveRequest,
    GenerateRequest,
    GenerateResponse,
    SaveActivityRequest,
)
from app.services import activity_service
from app.services.audit import record_audit
from app.services.content import ContentPack

router = APIRouter(prefix="/activities", tags=["activities"])


@router.post("/generate", response_model=GenerateResponse)
def generate_activities(
    payload: GenerateRequest,
    request: Request,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    content_pack: ContentPack = request.app.state.content_pack
    classroom = db.get(Classroom, payload.class_id)
    if classroom is None:
        raise AppError("CLASS_NOT_FOUND", "班级不存在", status_code=404)
    if classroom.teacher_id != user.id or classroom.org_id != user.org_id:
        raise AppError("FORBIDDEN", "无权为该班级生成活动", status_code=403)
    if not content_pack.is_theme_age_supported(classroom.age_band, payload.theme):
        raise AppError(
            "THEME_AGE_NOT_SUPPORTED",
            "该主题在当前班级年龄段不可用",
            status_code=400,
        )
    if not request.app.state.generation_limiter.allow(user.id):
        raise AppError("RATE_LIMITED", "生成请求过于频繁，请稍后再试", status_code=429)

    initial_state = {
        "class_id": classroom.id,
        "age_band": classroom.age_band,
        "theme": payload.theme,
        "materials": payload.materials,
        "duration_minutes": payload.duration_minutes,
        "notes": payload.notes,
        "repair_count": 0,
    }
    state = request.app.state.generation_graph.invoke(initial_state)
    candidates = state.get("candidates", [])
    meta = state.get("meta", {})

    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="activity.generate",
        resource_type="generation",
        metadata={
            "provider": meta.get("provider"),
            "model": meta.get("model"),
            "prompt_version": meta.get("prompt_version"),
            "latency_ms": meta.get("latency_ms"),
            "repair_count": meta.get("repair_count"),
            "mock": meta.get("mock"),
            "age_band": classroom.age_band,
            "theme": payload.theme,
            "class_id": classroom.id,
            "candidate_count": len(candidates),
        },
    )
    blocked_rule_ids = sorted(
        {
            hit.get("rule_id")
            for candidate in candidates
            for hit in (candidate.get("safety_review") or {}).get("blocked_rules", [])
            if hit.get("rule_id")
        }
    )
    if blocked_rule_ids:
        record_audit(
            db,
            org_id=user.org_id,
            actor_id=user.id,
            action="safety.blocked",
            resource_type="generation",
            metadata={
                "route": "POST /api/activities/generate",
                "rule_ids": blocked_rule_ids,
                "engine_version": content_pack.safety_rules.engine_version,
            },
        )
    db.commit()
    return {"candidates": candidates, "meta": meta}


@router.post("", response_model=ActivityDetailOut, status_code=201)
def create_activity(
    payload: SaveActivityRequest,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
    content_pack: ContentPack = Depends(get_content_pack),
) -> dict[str, Any]:
    return activity_service.create_activity(
        db, user=user, payload=payload, content_pack=content_pack
    )


@router.get("", response_model=ActivityListResponse)
def list_activities(
    class_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    theme: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return activity_service.list_activities(
        db,
        user=user,
        class_id=class_id,
        status=status,
        theme=theme,
        page=page,
        page_size=page_size,
    )


@router.get("/{activity_id}", response_model=ActivityDetailOut)
def get_activity(
    activity_id: str,
    user: User = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return activity_service.get_activity_detail(db, user=user, activity_id=activity_id)


@router.patch("/{activity_id}", response_model=ActivityDetailOut)
def update_activity(
    activity_id: str,
    payload: ActivityUpdateRequest,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
    content_pack: ContentPack = Depends(get_content_pack),
) -> dict[str, Any]:
    return activity_service.update_activity(
        db,
        user=user,
        activity_id=activity_id,
        payload=payload,
        content_pack=content_pack,
    )


@router.post("/{activity_id}/approve", response_model=ActivityDetailOut)
def approve_activity(
    activity_id: str,
    payload: ApproveRequest | None = None,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return activity_service.approve_activity(
        db,
        user=user,
        activity_id=activity_id,
        payload=payload or ApproveRequest(),
    )


@router.post("/{activity_id}/archive", response_model=ActivityDetailOut)
def archive_activity(
    activity_id: str,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return activity_service.archive_activity(db, user=user, activity_id=activity_id)
