from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.gateway.deps import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request, db: Session = Depends(get_db)) -> Any:
    settings = request.app.state.settings
    content_pack = request.app.state.content_pack
    provider_configured = True
    if settings.llm_provider == "deepseek":
        provider_configured = bool(
            settings.llm_base_url.strip()
            and settings.llm_api_key.strip()
            and settings.llm_model.strip()
        )
    payload: dict[str, Any] = {
        "provider": {
            "mode": settings.llm_provider,
            "configured": provider_configured,
        },
        "content": {
            "version": content_pack.content_version,
            "templates": len(content_pack.templates),
            "guidelines": len(content_pack.guidelines),
        },
        "safety_rules": {
            "engine_version": content_pack.safety_rules.engine_version,
        },
    }
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "error", **payload},
        )
    return {"status": "ok", "database": "ok", **payload}
