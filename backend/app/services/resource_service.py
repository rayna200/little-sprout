from __future__ import annotations

import json
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import new_id, utc_now_iso
from app.gateway.errors import AppError
from app.models.db import Resource, User
from app.schemas.resource import (
    ResourceCreate,
    ResourceImportPayload,
    ResourceUpdate,
)
from app.services.audit import record_audit

RESOURCE_CATEGORIES = {"guideline_excerpt", "activity_template", "reference"}
RESOURCE_STATUSES = {"draft", "reviewed", "archived"}
AGE_BANDS = {"3-4", "4-5", "5-6"}
_CONTENT_KEYS = {
    "category",
    "title",
    "summary",
    "body",
    "url",
    "age_band",
    "theme",
    "tags",
    "source_note",
}
_IMPORT_IGNORED_KEYS = {"id", "status", "version", "archived_at"}
MAX_IMPORT_ITEMS = 100


def _validation_errors(exc: Any, prefix: str = "") -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    for item in exc.errors():
        loc = ".".join(str(part) for part in item.get("loc", ()))
        field = f"{prefix}.{loc}" if prefix and loc else (prefix or loc or "$")
        errors.append(
            {
                "field": field,
                "message": str(item.get("msg", "字段校验失败")),
            }
        )
    return errors


def _tags_from_json(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _serialize(resource: Resource) -> dict[str, Any]:
    return {
        "id": resource.id,
        "org_id": resource.org_id,
        "category": resource.category,
        "title": resource.title,
        "summary": resource.summary,
        "body": resource.body,
        "url": resource.url,
        "age_band": resource.age_band,
        "theme": resource.theme,
        "tags": _tags_from_json(resource.tags_json),
        "source_note": resource.source_note,
        "status": resource.status,
        "version": resource.version,
        "created_by": resource.created_by,
        "updated_by": resource.updated_by,
        "created_at": resource.created_at,
        "updated_at": resource.updated_at,
        "archived_at": resource.archived_at,
    }


def _owned_resource(db: Session, user: User, resource_id: str) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None or resource.org_id != user.org_id:
        raise AppError("RESOURCE_NOT_FOUND", "资源不存在", status_code=404)
    return resource


def _record_resource_audit(
    db: Session,
    user: User,
    *,
    action: str,
    resource: Resource,
    resource_id: str | None = None,
) -> None:
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action=action,
        resource_type="resource",
        resource_id=resource_id or resource.id,
        metadata={
            "category": resource.category,
            "version": resource.version,
            "status": resource.status,
        },
    )


def _escape_like(value: str) -> str:
    return (
        value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )


def _search_filter(q: str):
    pattern = f"%{_escape_like(q.lower())}%"
    return or_(
        func.lower(Resource.title).like(pattern, escape="\\"),
        func.lower(func.coalesce(Resource.summary, "")).like(
            pattern, escape="\\"
        ),
        func.lower(func.coalesce(Resource.body, "")).like(
            pattern, escape="\\"
        ),
        func.lower(Resource.tags_json).like(pattern, escape="\\"),
    )


def list_resources(
    db: Session,
    *,
    user: User,
    q: str | None = None,
    category: str | None = None,
    age_band: str | None = None,
    theme: str | None = None,
    status: str | None = None,
    include_archived: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    if page < 1 or page_size < 1 or page_size > 100:
        raise AppError("INVALID_INPUT", "分页参数非法", status_code=400)
    if category is not None and category != "":
        if category not in RESOURCE_CATEGORIES:
            raise AppError("INVALID_INPUT", "category 参数非法", status_code=400)
    else:
        category = None
    if age_band is not None and age_band != "":
        if age_band not in AGE_BANDS:
            raise AppError("INVALID_INPUT", "age_band 参数非法", status_code=400)
    else:
        age_band = None
    if status is not None and status != "":
        if status not in RESOURCE_STATUSES:
            raise AppError("INVALID_INPUT", "status 参数非法", status_code=400)
    else:
        status = None
    theme_value = theme.strip() if theme and theme.strip() else None
    q_value = q.strip() if q and q.strip() else None

    stmt = select(Resource).where(Resource.org_id == user.org_id)
    if category is not None:
        stmt = stmt.where(Resource.category == category)
    if age_band is not None:
        stmt = stmt.where(Resource.age_band == age_band)
    if theme_value is not None:
        stmt = stmt.where(Resource.theme == theme_value)
    if status is not None:
        stmt = stmt.where(Resource.status == status)
    elif not include_archived:
        stmt = stmt.where(Resource.status != "archived")
    if q_value is not None:
        stmt = stmt.where(_search_filter(q_value))

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.scalars(
        stmt.order_by(Resource.updated_at.desc(), Resource.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [_serialize(row) for row in rows],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


def get_resource(db: Session, *, user: User, resource_id: str) -> dict[str, Any]:
    return _serialize(_owned_resource(db, user, resource_id))


def create_resource(
    db: Session, *, user: User, payload: ResourceCreate
) -> dict[str, Any]:
    now = utc_now_iso()
    resource = Resource(
        id=new_id("res"),
        org_id=user.org_id,
        category=payload.category,
        title=payload.title,
        summary=payload.summary,
        body=payload.body,
        url=payload.url,
        age_band=payload.age_band,
        theme=payload.theme,
        tags_json=json.dumps(payload.tags, ensure_ascii=False),
        source_note=payload.source_note,
        status="draft",
        version=1,
        created_by=user.id,
        updated_by=user.id,
        created_at=now,
        updated_at=now,
        archived_at=None,
    )
    db.add(resource)
    _record_resource_audit(db, user, action="resource.create", resource=resource)
    db.commit()
    return _serialize(resource)


def update_resource(
    db: Session,
    *,
    user: User,
    resource_id: str,
    payload: ResourceUpdate,
) -> dict[str, Any]:
    resource = _owned_resource(db, user, resource_id)
    if resource.status == "archived":
        raise AppError("RESOURCE_IMMUTABLE", "已归档资源不可编辑", status_code=409)
    if not payload.model_fields_set:
        raise AppError("INVALID_INPUT", "没有可更新字段", status_code=400)
    merged: dict[str, Any] = {
        "category": resource.category,
        "title": resource.title,
        "summary": resource.summary,
        "body": resource.body,
        "url": resource.url,
        "age_band": resource.age_band,
        "theme": resource.theme,
        "tags": _tags_from_json(resource.tags_json),
        "source_note": resource.source_note,
    }
    for field in payload.model_fields_set:
        merged[field] = getattr(payload, field)
    try:
        validated = ResourceCreate.model_validate(merged)
    except Exception as exc:
        raise AppError(
            "INVALID_INPUT",
            "资源字段校验失败",
            details={"errors": _validation_errors(exc)},
            status_code=400,
        ) from exc

    resource.category = validated.category
    resource.title = validated.title
    resource.summary = validated.summary
    resource.body = validated.body
    resource.url = validated.url
    resource.age_band = validated.age_band
    resource.theme = validated.theme
    resource.tags_json = json.dumps(validated.tags, ensure_ascii=False)
    resource.source_note = validated.source_note
    resource.version += 1
    resource.status = "draft"
    resource.updated_by = user.id
    resource.updated_at = utc_now_iso()
    _record_resource_audit(db, user, action="resource.update", resource=resource)
    db.commit()
    return _serialize(resource)


def review_resource(
    db: Session, *, user: User, resource_id: str
) -> dict[str, Any]:
    resource = _owned_resource(db, user, resource_id)
    if resource.status != "draft":
        raise AppError(
            "RESOURCE_IMMUTABLE", "仅草稿资源可审核", status_code=409
        )
    resource.status = "reviewed"
    resource.updated_by = user.id
    resource.updated_at = utc_now_iso()
    _record_resource_audit(db, user, action="resource.review", resource=resource)
    db.commit()
    return _serialize(resource)


def archive_resource(
    db: Session, *, user: User, resource_id: str
) -> dict[str, Any]:
    resource = _owned_resource(db, user, resource_id)
    if resource.status == "archived":
        raise AppError("RESOURCE_IMMUTABLE", "资源已归档", status_code=409)
    now = utc_now_iso()
    resource.status = "archived"
    resource.archived_at = now
    resource.updated_by = user.id
    resource.updated_at = now
    _record_resource_audit(db, user, action="resource.archive", resource=resource)
    db.commit()
    return _serialize(resource)


def export_resources(
    db: Session, *, user: User, include_archived: bool = False
) -> dict[str, Any]:
    stmt = select(Resource).where(Resource.org_id == user.org_id)
    if not include_archived:
        stmt = stmt.where(Resource.status != "archived")
    rows = db.scalars(
        stmt.order_by(Resource.updated_at.desc(), Resource.id.desc())
    ).all()
    items: list[dict[str, Any]] = []
    for row in rows:
        item: dict[str, Any] = {
            "category": row.category,
            "title": row.title,
            "summary": row.summary,
            "body": row.body,
            "url": row.url,
            "age_band": row.age_band,
            "theme": row.theme,
            "tags": _tags_from_json(row.tags_json),
            "source_note": row.source_note,
            "status": row.status,
            "version": row.version,
        }
        if include_archived:
            item["archived_at"] = row.archived_at
        items.append(item)
    return {
        "format_version": 1,
        "exported_at": utc_now_iso(),
        "resources": items,
    }


def import_resources(
    db: Session, *, user: User, payload: ResourceImportPayload
) -> dict[str, Any]:
    if payload.format_version != 1:
        raise AppError(
            "INVALID_INPUT", "format_version 必须为 1", status_code=400
        )
    if len(payload.resources) > MAX_IMPORT_ITEMS:
        raise AppError(
            "INVALID_INPUT",
            f"一次最多导入 {MAX_IMPORT_ITEMS} 项资源",
            status_code=400,
        )

    errors: list[dict[str, str]] = []
    validated_items: list[ResourceCreate] = []
    for idx, raw in enumerate(payload.resources):
        prefix = f"resources[{idx}]"
        if not isinstance(raw, dict):
            errors.append(
                {"field": prefix, "message": "资源项必须为对象"}
            )
            continue
        unknown = set(raw.keys()) - _CONTENT_KEYS - _IMPORT_IGNORED_KEYS
        if unknown:
            errors.append(
                {
                    "field": prefix,
                    "message": "包含不允许字段: " + ", ".join(sorted(unknown)),
                }
            )
            continue
        content = {key: value for key, value in raw.items() if key in _CONTENT_KEYS}
        try:
            validated_items.append(ResourceCreate.model_validate(content))
        except Exception as exc:
            errors.extend(_validation_errors(exc, prefix=prefix))

    if errors:
        raise AppError(
            "INVALID_INPUT",
            "导入资源校验失败",
            details={"errors": errors},
            status_code=400,
        )

    now = utc_now_iso()
    resource_ids: list[str] = []
    for validated in validated_items:
        resource = Resource(
            id=new_id("res"),
            org_id=user.org_id,
            category=validated.category,
            title=validated.title,
            summary=validated.summary,
            body=validated.body,
            url=validated.url,
            age_band=validated.age_band,
            theme=validated.theme,
            tags_json=json.dumps(validated.tags, ensure_ascii=False),
            source_note=validated.source_note,
            status="draft",
            version=1,
            created_by=user.id,
            updated_by=user.id,
            created_at=now,
            updated_at=now,
            archived_at=None,
        )
        db.add(resource)
        resource_ids.append(resource.id)
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="resource.import",
        resource_type="resource",
        resource_id=None,
        metadata={"imported": len(validated_items)},
    )
    db.commit()
    return {"imported": len(validated_items), "resource_ids": resource_ids}
