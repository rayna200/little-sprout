from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.gateway.deps import (
    get_content_pack,
    get_db,
    get_settings,
    require_admin,
)
from app.core.config import Settings
from app.models.db import User
from app.schemas.admin import (
    AdminOverviewResponse,
    AuditLogListResponse,
    ContentSourcesResponse,
    EvalRunsResponse,
    SafetyRulesResponse,
)
from app.services import admin_service
from app.services.content import ContentPack
from app.services.eval_report_service import list_eval_reports

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverviewResponse)
def admin_overview(
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.get_admin_overview(db, user=user)


@router.get("/audit-logs", response_model=AuditLogListResponse)
def admin_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    start_time: str | None = Query(default=None),
    end_time: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.list_admin_audit_logs(
        db,
        user=user,
        action=action,
        resource_type=resource_type,
        start_time=start_time,
        end_time=end_time,
        page=page,
        page_size=page_size,
    )


@router.get("/safety-rules", response_model=SafetyRulesResponse)
def admin_safety_rules(
    content_pack: ContentPack = Depends(get_content_pack),
    _user: User = Depends(require_admin),
) -> dict[str, Any]:
    return admin_service.get_safety_rules_summary(content_pack)


@router.get("/content-sources", response_model=ContentSourcesResponse)
def admin_content_sources(
    content_pack: ContentPack = Depends(get_content_pack),
    _user: User = Depends(require_admin),
) -> dict[str, Any]:
    return admin_service.get_content_sources_summary(content_pack)


@router.get("/eval-runs", response_model=EvalRunsResponse)
def admin_eval_runs(
    settings: Settings = Depends(get_settings),
    _user: User = Depends(require_admin),
) -> dict[str, Any]:
    return {"reports": list_eval_reports(settings.evals_reports_dir)}
