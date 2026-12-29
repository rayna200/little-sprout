from __future__ import annotations

import json
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import new_id, utc_now_iso
from app.gateway.errors import AppError
from app.models.db import (
    Activity,
    ActivityVersion,
    Classroom,
    ParentTask,
    SafetyReview,
    User,
)
from app.schemas.activity import (
    ActivityDetailOut,
    ActivityListResponse,
    ActivitySummaryOut,
    ActivityUpdateRequest,
    ApproveRequest,
    SaveActivityRequest,
)
from app.services.audit import record_audit
from app.services.content import ContentPack
from app.services.safety_engine import (
    ContentValidationError,
    SafetyReviewResult,
    review_safety,
    validate_content,
    validate_sources,
)


def _parse_json(text: str | None, default: Any) -> Any:
    if not text:
        return default
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return default


def _get_class_for_teacher(
    db: Session, user: User, class_id: str
) -> Classroom:
    classroom = db.get(Classroom, class_id)
    if classroom is None:
        raise AppError("CLASS_NOT_FOUND", "班级不存在", status_code=404)
    if classroom.teacher_id != user.id or classroom.org_id != user.org_id:
        raise AppError("FORBIDDEN", "无权访问该班级", status_code=403)
    return classroom


def _get_class_for_read(db: Session, user: User, class_id: str) -> Classroom:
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
    return classroom


def _get_activity_for_write(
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


def _get_activity_for_read(
    db: Session, user: User, activity_id: str
) -> Activity:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise AppError("ACTIVITY_NOT_FOUND", "活动不存在", status_code=404)
    if user.role == "teacher":
        classroom = db.get(Classroom, activity.class_id)
        if classroom is None or classroom.teacher_id != user.id:
            raise AppError("FORBIDDEN", "无权访问该活动", status_code=403)
    elif user.role == "admin":
        if activity.org_id != user.org_id:
            raise AppError("FORBIDDEN", "无权访问该活动", status_code=403)
    else:
        raise AppError("FORBIDDEN", "无权访问该活动", status_code=403)
    return activity


def _latest_review_for_version(
    db: Session, version_id: str | None
) -> SafetyReview | None:
    if not version_id:
        return None
    return db.scalar(
        select(SafetyReview)
        .where(SafetyReview.activity_version_id == version_id)
        .order_by(SafetyReview.created_at.desc(), SafetyReview.id.desc())
        .limit(1)
    )


def _serialize_version(version: ActivityVersion) -> dict[str, Any]:
    return {
        "id": version.id,
        "activity_id": version.activity_id,
        "version_no": version.version_no,
        "content": _parse_json(version.content_json, {}),
        "generation_meta": _parse_json(version.generation_meta_json, {}),
        "created_by": version.created_by,
        "created_at": version.created_at,
    }


def _serialize_review(review: SafetyReview) -> dict[str, Any]:
    return {
        "id": review.id,
        "activity_version_id": review.activity_version_id,
        "status": review.status,
        "warnings": _parse_json(review.warnings_json, []),
        "blocked_rules": _parse_json(review.blocked_rules_json, []),
        "engine_version": review.engine_version,
        "warnings_acknowledged": bool(review.warnings_acknowledged),
        "created_by": review.created_by,
        "created_at": review.created_at,
    }


def _detail_dict(db: Session, activity: Activity) -> dict[str, Any]:
    version = (
        db.get(ActivityVersion, activity.current_version_id)
        if activity.current_version_id
        else None
    )
    review = _latest_review_for_version(db, version.id if version else None)
    task_count = (
        db.scalar(
            select(func.count())
            .select_from(ParentTask)
            .where(ParentTask.activity_id == activity.id)
        )
        or 0
    )
    return {
        "id": activity.id,
        "org_id": activity.org_id,
        "class_id": activity.class_id,
        "teacher_id": activity.teacher_id,
        "title": activity.title,
        "age_band": activity.age_band,
        "theme": activity.theme,
        "status": activity.status,
        "current_version_id": activity.current_version_id,
        "created_at": activity.created_at,
        "updated_at": activity.updated_at,
        "approved_by": activity.approved_by,
        "approved_at": activity.approved_at,
        "archived_by": activity.archived_by,
        "archived_at": activity.archived_at,
        "current_version": _serialize_version(version) if version else None,
        "latest_safety_review": _serialize_review(review) if review else None,
        "parent_task_count": int(task_count),
    }


def _audit_blocked(
    db: Session,
    user: User,
    *,
    route: str,
    review: SafetyReviewResult,
    activity_id: str | None = None,
) -> None:
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="safety.blocked",
        resource_type="activity",
        resource_id=activity_id,
        metadata={
            "route": route,
            "rule_ids": [hit.rule_id for hit in review.blocked_rules],
            "engine_version": review.engine_version,
        },
    )


def create_activity(
    db: Session,
    *,
    user: User,
    payload: SaveActivityRequest,
    content_pack: ContentPack,
) -> dict[str, Any]:
    classroom = _get_class_for_teacher(db, user, payload.class_id)
    if not content_pack.is_theme_age_supported(classroom.age_band, payload.theme):
        raise AppError(
            "THEME_AGE_NOT_SUPPORTED",
            "该主题在当前班级年龄段不可用",
            status_code=400,
        )
    try:
        content = validate_content(
            payload.candidate, expected_age_band=classroom.age_band
        )
    except ContentValidationError as exc:
        raise AppError(
            "SCHEMA_VALIDATION_FAILED",
            "候选内容未通过结构校验",
            details={"errors": exc.errors},
            status_code=422,
        ) from exc

    retrieval = content_pack.retrieve(
        classroom.age_band, payload.theme, content.materials
    )
    if retrieval is None:
        raise AppError(
            "THEME_AGE_NOT_SUPPORTED",
            "该主题在当前班级年龄段不可用",
            status_code=400,
        )
    try:
        validate_sources(content.sources, retrieval.source_ids)
    except ContentValidationError as exc:
        raise AppError(
            "SCHEMA_VALIDATION_FAILED",
            "候选来源校验失败",
            details={"errors": exc.errors},
            status_code=422,
        ) from exc

    content_dict = content.model_dump(mode="json")
    review = review_safety(content_dict, classroom.age_band, content_pack.safety_rules)
    if review.status == "blocked":
        _audit_blocked(db, user, route="POST /api/activities", review=review)
        db.commit()
        raise AppError(
            "SAFETY_BLOCKED",
            "候选活动未通过安全审核",
            details={
                "blocked_rules": [hit.model_dump() for hit in review.blocked_rules],
                "engine_version": review.engine_version,
            },
            status_code=422,
        )

    now = utc_now_iso()
    activity_id = new_id("act")
    version_id = new_id("ver")
    activity = Activity(
        id=activity_id,
        org_id=user.org_id,
        class_id=classroom.id,
        teacher_id=user.id,
        title=content.title,
        age_band=classroom.age_band,
        theme=payload.theme,
        status="draft",
        current_version_id=version_id,
        created_at=now,
        updated_at=now,
    )
    version = ActivityVersion(
        id=version_id,
        activity_id=activity_id,
        version_no=1,
        content_json=json.dumps(content_dict, ensure_ascii=False),
        sources_json=json.dumps(content.sources, ensure_ascii=False),
        generation_meta_json=json.dumps(
            {
                "provider": None,
                "model": None,
                "prompt_version": None,
                "latency_ms": 0,
                "repair_count": 0,
                "mock": True,
                "source": "saved_candidate",
            },
            ensure_ascii=False,
        ),
        created_by=user.id,
        created_at=now,
    )
    safety_review = SafetyReview(
        id=new_id("srev"),
        activity_version_id=version_id,
        status=review.status,
        blocked_rules_json=json.dumps(
            [hit.model_dump() for hit in review.blocked_rules], ensure_ascii=False
        ),
        warnings_json=json.dumps(
            [hit.model_dump() for hit in review.warnings], ensure_ascii=False
        ),
        engine_version=review.engine_version,
        warnings_acknowledged=0,
        created_by="system",
        created_at=now,
    )
    db.add(activity)
    db.add(version)
    db.add(safety_review)
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="activity.create",
        resource_type="activity",
        resource_id=activity_id,
        metadata={"version_id": version_id, "status": "draft"},
    )
    db.commit()
    detail = _detail_dict(db, activity)
    ActivityDetailOut.model_validate(detail)
    return detail


def update_activity(
    db: Session,
    *,
    user: User,
    activity_id: str,
    payload: ActivityUpdateRequest,
    content_pack: ContentPack,
) -> dict[str, Any]:
    activity, _classroom = _get_activity_for_write(db, user, activity_id)
    if activity.status != "draft":
        raise AppError("ACTIVITY_IMMUTABLE", "已确认或已归档活动不可修改", status_code=409)
    if not activity.current_version_id:
        raise AppError("ACTIVITY_NOT_FOUND", "活动版本不存在", status_code=404)
    current_version = db.get(ActivityVersion, activity.current_version_id)
    if current_version is None:
        raise AppError("ACTIVITY_NOT_FOUND", "活动版本不存在", status_code=404)
    existing = _parse_json(current_version.content_json, {})
    updates = payload.model_dump(exclude_unset=True)
    merged = {**existing, **updates}

    retrieval = content_pack.retrieve(
        activity.age_band, activity.theme, merged.get("materials", [])
    )
    if retrieval is None:
        raise AppError(
            "THEME_AGE_NOT_SUPPORTED",
            "该主题在当前班级年龄段不可用",
            status_code=400,
        )
    merged["sources"] = retrieval.source_ids
    try:
        content = validate_content(merged, expected_age_band=activity.age_band)
        validate_sources(content.sources, retrieval.source_ids)
    except ContentValidationError as exc:
        raise AppError(
            "SCHEMA_VALIDATION_FAILED",
            "活动内容未通过结构校验",
            details={"errors": exc.errors},
            status_code=422,
        ) from exc

    content_dict = content.model_dump(mode="json")
    review = review_safety(content_dict, activity.age_band, content_pack.safety_rules)
    if review.status == "blocked":
        _audit_blocked(
            db,
            user,
            route="PATCH /api/activities/:id",
            review=review,
            activity_id=activity.id,
        )
        db.commit()
        raise AppError(
            "SAFETY_BLOCKED",
            "活动内容未通过安全审核",
            details={
                "blocked_rules": [hit.model_dump() for hit in review.blocked_rules],
                "engine_version": review.engine_version,
            },
            status_code=422,
        )

    max_version_no = (
        db.scalar(
            select(func.max(ActivityVersion.version_no)).where(
                ActivityVersion.activity_id == activity.id
            )
        )
        or 0
    )
    now = utc_now_iso()
    new_version_id = new_id("ver")
    new_version = ActivityVersion(
        id=new_version_id,
        activity_id=activity.id,
        version_no=int(max_version_no) + 1,
        content_json=json.dumps(content_dict, ensure_ascii=False),
        sources_json=json.dumps(content.sources, ensure_ascii=False),
        generation_meta_json=json.dumps(
            {
                "provider": None,
                "model": None,
                "prompt_version": None,
                "latency_ms": 0,
                "repair_count": 0,
                "mock": True,
                "source": "edit",
            },
            ensure_ascii=False,
        ),
        created_by=user.id,
        created_at=now,
    )
    new_review = SafetyReview(
        id=new_id("srev"),
        activity_version_id=new_version_id,
        status=review.status,
        blocked_rules_json=json.dumps(
            [hit.model_dump() for hit in review.blocked_rules], ensure_ascii=False
        ),
        warnings_json=json.dumps(
            [hit.model_dump() for hit in review.warnings], ensure_ascii=False
        ),
        engine_version=review.engine_version,
        warnings_acknowledged=0,
        created_by="system",
        created_at=now,
    )
    activity.title = content.title
    activity.current_version_id = new_version_id
    activity.updated_at = now
    db.add(new_version)
    db.add(new_review)
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="activity.update",
        resource_type="activity",
        resource_id=activity.id,
        metadata={"version_id": new_version_id, "version_no": new_version.version_no},
    )
    db.commit()
    detail = _detail_dict(db, activity)
    ActivityDetailOut.model_validate(detail)
    return detail


def approve_activity(
    db: Session,
    *,
    user: User,
    activity_id: str,
    payload: ApproveRequest,
) -> dict[str, Any]:
    activity, _classroom = _get_activity_for_write(db, user, activity_id)
    if activity.status != "draft":
        raise AppError("ACTIVITY_IMMUTABLE", "该状态不可确认", status_code=409)
    version = (
        db.get(ActivityVersion, activity.current_version_id)
        if activity.current_version_id
        else None
    )
    review = _latest_review_for_version(db, version.id if version else None)
    if version is None or review is None or review.status != "passed":
        raise AppError(
            "ACTIVITY_NOT_APPROVED",
            "最新版本未通过安全审核，无法确认",
            status_code=409,
        )
    warnings = _parse_json(review.warnings_json, [])
    if warnings and not payload.warnings_acknowledged:
        raise AppError(
            "WARNINGS_NOT_ACKNOWLEDGED",
            "存在需要确认的安全警告，请先确认",
            details={"warnings": warnings},
            status_code=409,
        )
    if warnings and payload.warnings_acknowledged:
        review.warnings_acknowledged = 1
    now = utc_now_iso()
    activity.status = "approved"
    activity.approved_by = user.id
    activity.approved_at = now
    activity.updated_at = now
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="activity.approve",
        resource_type="activity",
        resource_id=activity.id,
        metadata={
            "version_id": version.id,
            "warnings_acknowledged": bool(payload.warnings_acknowledged and warnings),
        },
    )
    db.commit()
    detail = _detail_dict(db, activity)
    ActivityDetailOut.model_validate(detail)
    return detail


def archive_activity(
    db: Session,
    *,
    user: User,
    activity_id: str,
) -> dict[str, Any]:
    activity, _classroom = _get_activity_for_write(db, user, activity_id)
    if activity.status == "archived":
        raise AppError("ACTIVITY_IMMUTABLE", "活动已归档", status_code=409)
    now = utc_now_iso()
    activity.status = "archived"
    activity.archived_by = user.id
    activity.archived_at = now
    activity.updated_at = now
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="activity.archive",
        resource_type="activity",
        resource_id=activity.id,
        metadata={"status": "archived"},
    )
    db.commit()
    detail = _detail_dict(db, activity)
    ActivityDetailOut.model_validate(detail)
    return detail


def get_activity_detail(
    db: Session, *, user: User, activity_id: str
) -> dict[str, Any]:
    activity = _get_activity_for_read(db, user, activity_id)
    detail = _detail_dict(db, activity)
    ActivityDetailOut.model_validate(detail)
    return detail


def list_activities(
    db: Session,
    *,
    user: User,
    class_id: str | None = None,
    status: str | None = None,
    theme: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    if status is not None and status not in {"draft", "approved", "archived"}:
        raise AppError("INVALID_INPUT", "status 参数非法", status_code=400)
    if page < 1 or page_size < 1 or page_size > 100:
        raise AppError("INVALID_INPUT", "分页参数非法", status_code=400)

    stmt = select(Activity)
    if user.role == "teacher":
        own_class_ids = select(Classroom.id).where(
            Classroom.teacher_id == user.id
        )
        stmt = stmt.where(Activity.class_id.in_(own_class_ids))
        if class_id is not None:
            classroom = db.get(Classroom, class_id)
            if classroom is None:
                raise AppError("CLASS_NOT_FOUND", "班级不存在", status_code=404)
            if classroom.teacher_id != user.id:
                raise AppError("FORBIDDEN", "无权访问该班级", status_code=403)
            stmt = stmt.where(Activity.class_id == class_id)
    elif user.role == "admin":
        stmt = stmt.where(Activity.org_id == user.org_id)
        if class_id is not None:
            classroom = _get_class_for_read(db, user, class_id)
            stmt = stmt.where(Activity.class_id == classroom.id)
    else:
        raise AppError("FORBIDDEN", "无权访问活动", status_code=403)

    if status is not None:
        stmt = stmt.where(Activity.status == status)
    if theme is not None:
        stmt = stmt.where(Activity.theme == theme)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.order_by(Activity.created_at.desc(), Activity.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        ActivitySummaryOut(
            id=row.id,
            org_id=row.org_id,
            class_id=row.class_id,
            teacher_id=row.teacher_id,
            title=row.title,
            age_band=row.age_band,  # type: ignore[arg-type]
            theme=row.theme,
            status=row.status,  # type: ignore[arg-type]
            current_version_id=row.current_version_id,
            created_at=row.created_at,
            updated_at=row.updated_at,
        ).model_dump()
        for row in rows
    ]
    response = ActivityListResponse(
        items=items, page=page, page_size=page_size, total=total  # type: ignore[arg-type]
    )
    return response.model_dump()
