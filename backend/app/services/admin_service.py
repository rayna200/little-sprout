from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.gateway.errors import AppError
from app.models.db import (
    Activity,
    AuditLog,
    Classroom,
    ParentFeedback,
    ParentTask,
    User,
)
from app.services.content import ContentPack


def _parse_metadata(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return value if isinstance(value, dict) else {"value": value}


def _parse_time_filter(value: str | None, field_name: str) -> datetime | None:
    if value is None or value == "":
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise AppError(
            "INVALID_INPUT",
            f"{field_name} 必须是 ISO 8601 时间",
            status_code=400,
        ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def get_admin_overview(db: Session, *, user: User) -> dict[str, Any]:
    org_id = user.org_id

    classes = int(
        db.scalar(
            select(func.count())
            .select_from(Classroom)
            .where(Classroom.org_id == org_id)
        )
        or 0
    )
    teachers = int(
        db.scalar(
            select(func.count())
            .select_from(User)
            .where(User.org_id == org_id, User.role == "teacher")
        )
        or 0
    )
    activities = int(
        db.scalar(
            select(func.count())
            .select_from(Activity)
            .where(Activity.org_id == org_id)
        )
        or 0
    )
    approved_activities = int(
        db.scalar(
            select(func.count())
            .select_from(Activity)
            .where(
                Activity.org_id == org_id, Activity.status == "approved"
            )
        )
        or 0
    )
    parent_tasks = int(
        db.scalar(
            select(func.count())
            .select_from(ParentTask)
            .join(Activity, ParentTask.activity_id == Activity.id)
            .where(Activity.org_id == org_id)
        )
        or 0
    )
    feedbacks = int(
        db.scalar(
            select(func.count())
            .select_from(ParentFeedback)
            .join(ParentTask, ParentFeedback.parent_task_id == ParentTask.id)
            .join(Activity, ParentTask.activity_id == Activity.id)
            .where(Activity.org_id == org_id)
        )
        or 0
    )
    blocks = db.scalars(
        select(AuditLog)
        .where(
            AuditLog.org_id == org_id,
            AuditLog.action == "safety.blocked",
        )
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(10)
    ).all()
    return {
        "org_id": org_id,
        "counts": {
            "classes": classes,
            "teachers": teachers,
            "activities": activities,
            "approved_activities": approved_activities,
            "parent_tasks": parent_tasks,
            "feedbacks": feedbacks,
        },
        "recent_safety_blocks": [
            {
                "id": item.id,
                "action": item.action,
                "resource_type": item.resource_type,
                "resource_id": item.resource_id,
                "metadata": _parse_metadata(item.metadata_json),
                "created_at": item.created_at,
            }
            for item in blocks
        ],
    }


def list_admin_audit_logs(
    db: Session,
    *,
    user: User,
    action: str | None = None,
    resource_type: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    start_dt = _parse_time_filter(start_time, "start_time")
    end_dt = _parse_time_filter(end_time, "end_time")
    if start_dt is not None and end_dt is not None and start_dt > end_dt:
        raise AppError(
            "INVALID_INPUT",
            "start_time 不能晚于 end_time",
            status_code=400,
        )

    stmt = select(AuditLog).where(AuditLog.org_id == user.org_id)
    if action is not None and action != "":
        stmt = stmt.where(AuditLog.action == action)
    if resource_type is not None and resource_type != "":
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    rows = db.scalars(
        stmt.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    ).all()

    if start_dt is not None or end_dt is not None:
        filtered: list[AuditLog] = []
        for row in rows:
            try:
                created = _parse_time_filter(row.created_at, "created_at")
            except AppError:
                continue
            if created is None:
                continue
            if start_dt is not None and created < start_dt:
                continue
            if end_dt is not None and created > end_dt:
                continue
            filtered.append(row)
        rows = filtered

    total = len(rows)
    start = (page - 1) * page_size
    page_rows = rows[start : start + page_size]
    return {
        "items": [
            {
                "id": row.id,
                "org_id": row.org_id,
                "actor_id": row.actor_id,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "metadata": _parse_metadata(row.metadata_json),
                "created_at": row.created_at,
            }
            for row in page_rows
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


def get_safety_rules_summary(content_pack: ContentPack) -> dict[str, Any]:
    rules = content_pack.safety_rules

    def _summary(rule) -> dict[str, Any]:  # type: ignore[no-untyped-def]
        return {
            "id": rule.id,
            "name": rule.name or rule.id,
            "message": rule.message,
        }

    return {
        "engine_version": rules.engine_version,
        "hard_blocks": [_summary(rule) for rule in rules.hard_blocks],
        "warnings": [_summary(rule) for rule in rules.warnings],
        "content_redlines": [
            _summary(rule) for rule in rules.content_redlines
        ],
        "age_gate": {
            "global_blocked_keywords": list(
                rules.age_gate.global_blocked_keywords
            ),
            "bands": {
                band: {
                    "min_steps": band_rules.min_steps,
                    "max_steps": band_rules.max_steps,
                    "min_minutes": band_rules.min_minutes,
                    "max_minutes": band_rules.max_minutes,
                }
                for band, band_rules in sorted(rules.age_gate.bands.items())
            },
        },
    }


def get_content_sources_summary(content_pack: ContentPack) -> dict[str, Any]:
    templates = sorted(
        content_pack.templates.values(), key=lambda t: t.source_id
    )
    guidelines = sorted(
        content_pack.guidelines.values(), key=lambda g: g.source_id
    )
    return {
        "content_version": content_pack.content_version,
        "templates": [
            {
                "source_id": template.source_id,
                "id": template.id,
                "title": template.title,
                "theme": template.theme,
                "age_band": template.age_band,
                "domain": template.domain,
                "duration_minutes": template.duration_minutes,
                "status": template.status,
                "version": template.version,
                "safety_rule_refs": list(template.safety_rule_refs),
                "source_ids": list(template.source_ids),
            }
            for template in templates
        ],
        "guidelines": [
            {
                "source_id": guideline.source_id,
                "id": guideline.id,
                "title": guideline.title,
                "issuer": guideline.issuer,
                "year": guideline.year,
                "document_no": guideline.document_no,
                "tags": list(guideline.tags),
                "url": guideline.url,
                "license_note": guideline.license_note,
            }
            for guideline in guidelines
        ],
    }
