from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core.database import new_id, utc_now_iso
from app.models.db import AuditLog


def record_audit(
    db: Session,
    *,
    org_id: str,
    actor_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        id=new_id("aud"),
        org_id=org_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
        created_at=utc_now_iso(),
    )
    db.add(entry)
    return entry
