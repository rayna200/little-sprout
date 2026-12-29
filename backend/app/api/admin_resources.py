from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.gateway.deps import admin_write_rate_limit, get_db, require_admin
from app.models.db import User
from app.schemas.resource import (
    ResourceCreate,
    ResourceExportResponse,
    ResourceImportPayload,
    ResourceImportResponse,
    ResourceListResponse,
    ResourceOut,
    ResourceUpdate,
)
from app.services import resource_service

router = APIRouter(prefix="/admin/resources", tags=["admin-resources"])


@router.get("/export", response_model=ResourceExportResponse)
def export_resources(
    include_archived: bool = Query(default=False),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.export_resources(
        db, user=user, include_archived=include_archived
    )


@router.post("/import", response_model=ResourceImportResponse, status_code=201)
def import_resources(
    payload: ResourceImportPayload,
    user: User = Depends(admin_write_rate_limit),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.import_resources(db, user=user, payload=payload)


@router.get("", response_model=ResourceListResponse)
def list_resources(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    age_band: str | None = Query(default=None),
    theme: str | None = Query(default=None),
    status: str | None = Query(default=None),
    include_archived: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.list_resources(
        db,
        user=user,
        q=q,
        category=category,
        age_band=age_band,
        theme=theme,
        status=status,
        include_archived=include_archived,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ResourceOut, status_code=201)
def create_resource(
    payload: ResourceCreate,
    user: User = Depends(admin_write_rate_limit),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.create_resource(db, user=user, payload=payload)


@router.get("/{resource_id}", response_model=ResourceOut)
def get_resource(
    resource_id: str,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.get_resource(
        db, user=user, resource_id=resource_id
    )


@router.patch("/{resource_id}", response_model=ResourceOut)
def update_resource(
    resource_id: str,
    payload: ResourceUpdate,
    user: User = Depends(admin_write_rate_limit),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.update_resource(
        db, user=user, resource_id=resource_id, payload=payload
    )


@router.post("/{resource_id}/review", response_model=ResourceOut)
def review_resource(
    resource_id: str,
    user: User = Depends(admin_write_rate_limit),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.review_resource(
        db, user=user, resource_id=resource_id
    )


@router.post("/{resource_id}/archive", response_model=ResourceOut)
def archive_resource(
    resource_id: str,
    user: User = Depends(admin_write_rate_limit),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return resource_service.archive_resource(
        db, user=user, resource_id=resource_id
    )
