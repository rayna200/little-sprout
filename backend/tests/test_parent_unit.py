from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.application import _redact_log_path
from app.core.security import generate_parent_token, hash_parent_token
from app.models.db import ParentTask
from app.services.parent_task_service import derive_task_status


def test_parent_token_length_hash_and_uniqueness():
    token = generate_parent_token()
    assert isinstance(token, str)
    assert len(token) >= 43  # 32 random bytes base64url without padding
    digest = hash_parent_token(token)
    assert len(digest) == 64
    assert digest == hash_parent_token(token)
    assert all(ch in "0123456789abcdef" for ch in digest)
    assert generate_parent_token() != token
    assert hash_parent_token(generate_parent_token()) != digest


def test_derive_task_status_priority():
    now = datetime.now(timezone.utc)
    active = ParentTask(
        id="ptask_1",
        activity_id="act_1",
        activity_version_id="ver_1",
        token_hash="h",
        expires_at=(now + timedelta(days=1)).isoformat(),
        revoked_at=None,
        created_by="usr_1",
        created_at=now.isoformat(),
    )
    assert derive_task_status(active, now) == "active"

    expired = ParentTask(
        id="ptask_2",
        activity_id="act_1",
        activity_version_id="ver_1",
        token_hash="h2",
        expires_at=(now - timedelta(seconds=1)).isoformat(),
        revoked_at=None,
        created_by="usr_1",
        created_at=now.isoformat(),
    )
    assert derive_task_status(expired, now) == "expired"

    revoked = ParentTask(
        id="ptask_3",
        activity_id="act_1",
        activity_version_id="ver_1",
        token_hash="h3",
        expires_at=(now - timedelta(days=1)).isoformat(),
        revoked_at=now.isoformat(),
        created_by="usr_1",
        created_at=now.isoformat(),
    )
    assert derive_task_status(revoked, now) == "revoked"


def test_redact_log_path():
    assert (
        _redact_log_path("/api/parent/tasks/abc123")
        == "/api/parent/tasks/[redacted]"
    )
    assert (
        _redact_log_path("/api/parent/tasks/abc123/feedback")
        == "/api/parent/tasks/[redacted]/feedback"
    )
    assert _redact_log_path("/api/activities/act_1") == "/api/activities/act_1"
    assert _redact_log_path("/api/health") == "/api/health"
