from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.security import hash_parent_token
from app.models.db import AuditLog, ParentFeedback, ParentTask
from tests.conftest import login_headers
from tests.helpers import (
    create_activity_via_api,
    create_parent_task_via_api,
)


def _setup_task(client, headers, app, *, approve=True):
    activity = create_activity_via_api(client, headers, approve=approve)
    created = create_parent_task_via_api(client, headers, activity["id"])
    return activity, created


def test_acl06_parent_public_snapshot_anonymous_whitelist(client, teacher_headers, app):
    activity, created = _setup_task(client, teacher_headers, app)
    response = client.get(f"/api/parent/tasks/{created['token']}")
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {
        "title",
        "age_band",
        "home_extension",
        "materials",
        "safety_notes",
        "feedback_status",
        "feedback_text",
    }
    content = activity["current_version"]["content"]
    assert body["title"] == content["title"]
    assert body["age_band"] == activity["age_band"]
    assert body["home_extension"] == content["home_extension"]
    assert body["materials"] == content["materials"]
    assert body["safety_notes"] == content["safety_notes"]
    assert body["feedback_status"] is None
    assert body["feedback_text"] is None
    text = response.text
    assert created["token"] not in text
    for forbidden in (
        "示范幼儿园",
        "中班A",
        "演示教师",
        "org_demo",
        "cls_demo",
        "usr_teacher_demo",
        "ptask_",
        "act_",
        "ver_",
        "SR-W",
        "SR-0",
    ):
        assert forbidden not in text, forbidden


def _error_signature(response):
    body = response.json()
    return response.status_code, body["error"]["code"], body["error"]["message"], body["error"]["details"]


def test_acl07_acl08_acl09_uniform_404_for_expired_revoked_random(client, teacher_headers, app):
    # expired
    _, expired_task = _setup_task(client, teacher_headers, app)
    with app.state.session_factory() as db:
        task = db.get(ParentTask, expired_task["task_id"])
        assert task is not None
        task.expires_at = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).replace(microsecond=0).isoformat()
        db.commit()

    # revoked
    _, revoked_task = _setup_task(client, teacher_headers, app)
    revoked_response = client.delete(
        f"/api/parent-tasks/{revoked_task['task_id']}", headers=teacher_headers
    )
    assert revoked_response.status_code == 200

    expired_get = client.get(f"/api/parent/tasks/{expired_task['token']}")
    revoked_get = client.get(f"/api/parent/tasks/{revoked_task['token']}")
    random_get = client.get("/api/parent/tasks/this-token-does-not-exist")
    assert _error_signature(expired_get) == _error_signature(revoked_get)
    assert _error_signature(expired_get) == _error_signature(random_get)
    assert expired_get.status_code == 404
    assert expired_get.json()["error"]["code"] == "TASK_NOT_FOUND"

    expired_post = client.post(
        f"/api/parent/tasks/{expired_task['token']}/feedback",
        json={"status": "done"},
    )
    revoked_post = client.post(
        f"/api/parent/tasks/{revoked_task['token']}/feedback",
        json={"status": "done"},
    )
    random_post = client.post(
        "/api/parent/tasks/this-token-does-not-exist/feedback",
        json={"status": "done"},
    )
    assert _error_signature(expired_post) == _error_signature(revoked_post)
    assert _error_signature(expired_post) == _error_signature(random_post)
    assert expired_post.status_code == 404
    assert expired_post.json()["error"]["code"] == "TASK_NOT_FOUND"
    assert expired_task["token"] not in expired_get.text
    assert revoked_task["token"] not in revoked_get.text


def test_parent_snapshot_survives_activity_archive(client, teacher_headers, app):
    activity, created = _setup_task(client, teacher_headers, app)
    before = client.get(f"/api/parent/tasks/{created['token']}").json()
    archived = client.post(
        f"/api/activities/{activity['id']}/archive", headers=teacher_headers
    )
    assert archived.status_code == 200
    after_response = client.get(f"/api/parent/tasks/{created['token']}")
    assert after_response.status_code == 200
    assert after_response.json() == before


def test_feedback_upsert_func10(client, teacher_headers, app):
    activity, created = _setup_task(client, teacher_headers, app)
    token = created["token"]
    first = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "done", "feedback_text": "已完成"},
    )
    assert first.status_code == 200
    assert first.json() == {"status": "done", "feedback_text": "已完成"}
    snapshot = client.get(f"/api/parent/tasks/{token}").json()
    assert snapshot["feedback_status"] == "done"
    assert snapshot["feedback_text"] == "已完成"

    with app.state.session_factory() as db:
        rows = db.scalars(select(ParentFeedback)).all()
        assert len(rows) == 1
        row_id = rows[0].id
        first_created_at = rows[0].created_at

    second = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "partial", "feedback_text": "做了一半"},
    )
    assert second.status_code == 200
    assert second.json() == {"status": "partial", "feedback_text": "做了一半"}
    snapshot = client.get(f"/api/parent/tasks/{token}").json()
    assert snapshot["feedback_status"] == "partial"
    assert snapshot["feedback_text"] == "做了一半"

    with app.state.session_factory() as db:
        rows = db.scalars(select(ParentFeedback)).all()
        assert len(rows) == 1
        assert rows[0].id == row_id
        assert rows[0].status == "partial"
        assert rows[0].feedback_text == "做了一半"
        assert rows[0].created_at >= first_created_at
        audits = db.scalars(
            select(AuditLog).where(AuditLog.action == "parent_feedback.submit")
        ).all()
        assert len(audits) == 2
        for audit in audits:
            metadata = audit.metadata_json
            assert "已完成" not in metadata
            assert "做了一半" not in metadata
            assert token not in metadata
            assert audit.actor_id is None
            assert audit.org_id == "org_demo"

    overview = client.get("/api/classes/cls_demo/overview", headers=teacher_headers)
    assert overview.status_code == 200
    assert overview.json()["task_status_distribution"]["partial"] == 1
    assert overview.json()["task_status_distribution"]["done"] == 0
    assert overview.json()["parent_task_count"] == 1


def test_acl12_feedback_length_status_and_plain_text(client, teacher_headers, app):
    activity, created = _setup_task(client, teacher_headers, app)
    token = created["token"]

    too_long = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "done", "feedback_text": "字" * 301},
    )
    assert too_long.status_code == 400
    assert too_long.json()["error"]["code"] == "INVALID_INPUT"

    bad_status = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "maybe"},
    )
    assert bad_status.status_code == 400
    assert bad_status.json()["error"]["code"] == "INVALID_INPUT"

    script_text = "<script>alert(1)</script>"
    plain = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "done", "feedback_text": script_text},
    )
    assert plain.status_code == 200
    assert plain.json()["feedback_text"] == script_text
    snapshot = client.get(f"/api/parent/tasks/{token}").json()
    assert snapshot["feedback_text"] == script_text

    exact = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "partial", "feedback_text": "字" * 300},
    )
    assert exact.status_code == 200
    assert len(exact.json()["feedback_text"]) == 300

    no_text = client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "not_done"},
    )
    assert no_text.status_code == 200
    assert no_text.json()["feedback_text"] is None
    with app.state.session_factory() as db:
        rows = db.scalars(select(ParentFeedback)).all()
        assert len(rows) == 1
        assert rows[0].feedback_text is None


def test_parent_public_rate_limit(app_factory):
    from fastapi.testclient import TestClient

    app = app_factory(parent_rate_limit_requests=2, parent_rate_limit_window_seconds=60)
    client = TestClient(app)
    teacher = login_headers(client, "teacher_demo", "demo-pass-123")
    activity = create_activity_via_api(client, teacher, approve=True)
    created = create_parent_task_via_api(client, teacher, activity["id"])
    token = created["token"]

    assert client.get(f"/api/parent/tasks/{token}").status_code == 200
    assert client.get(f"/api/parent/tasks/{token}").status_code == 200
    third = client.get(f"/api/parent/tasks/{token}")
    assert third.status_code == 429
    assert third.json()["error"]["code"] == "RATE_LIMITED"
    # Feedback shares the same limiter and is also limited before token lookup.
    feedback = client.post(
        f"/api/parent/tasks/{token}/feedback", json={"status": "done"}
    )
    assert feedback.status_code == 429
    assert feedback.json()["error"]["code"] == "RATE_LIMITED"
    assert token not in feedback.text


def test_token_not_in_logs_audit_or_errors(client, teacher_headers, app, caplog):
    caplog.set_level(logging.INFO, logger="littlesprout")
    activity = create_activity_via_api(client, teacher_headers, approve=True)
    created = create_parent_task_via_api(client, teacher_headers, activity["id"])
    token = created["token"]
    token_hash = hash_parent_token(token)
    assert token in created["url"]

    client.get(f"/api/parent/tasks/{token}")
    client.post(
        f"/api/parent/tasks/{token}/feedback",
        json={"status": "done", "feedback_text": "隐私反馈文本"},
    )
    revoked = client.delete(
        f"/api/parent-tasks/{created['task_id']}", headers=teacher_headers
    )
    assert revoked.status_code == 200
    expired_like = client.get(f"/api/parent/tasks/{token}")
    assert expired_like.status_code == 404
    assert token not in expired_like.text
    assert token_hash not in expired_like.text

    logs = "\n".join(record.getMessage() for record in caplog.records)
    assert token not in logs
    assert token_hash not in logs
    assert "隐私反馈文本" not in logs
    assert "/api/parent/tasks/[redacted]" in logs
    assert logging.getLogger("uvicorn.access").disabled is True

    with app.state.session_factory() as db:
        audits = db.scalars(select(AuditLog)).all()
        joined = "\n".join(audit.metadata_json for audit in audits)
        assert token not in joined
        assert token_hash not in joined
        assert "隐私反馈文本" not in joined
        actions = {audit.action for audit in audits}
        assert {"parent_task.create", "parent_feedback.submit", "parent_task.revoke"}.issubset(actions)

    with app.state.session_factory() as db:
        task = db.get(ParentTask, created["task_id"])
        assert task is not None
        assert task.token_hash == token_hash
        assert token not in task.token_hash


def test_parent_token_hash_helper():
    from app.core.security import generate_parent_token, hash_parent_token

    token = generate_parent_token()
    assert len(hash_parent_token(token)) == 64


def test_parent_public_get_does_not_write_audit(client, teacher_headers, app):
    _, created = _setup_task(client, teacher_headers, app)
    with app.state.session_factory() as db:
        before = db.scalar(select(func.count()).select_from(AuditLog))
    assert client.get(f"/api/parent/tasks/{created['token']}").status_code == 200
    with app.state.session_factory() as db:
        after = db.scalar(select(func.count()).select_from(AuditLog))
    assert after == before
