from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.database import new_id, utc_now_iso
from app.models.db import AuditLog, Organization, ParentTask, User
from tests.conftest import login_headers
from tests.helpers import (
    create_activity_via_api,
    create_parent_task_via_api,
)


def _approved(client, headers, **kwargs):
    return create_activity_via_api(client, headers, approve=True, **kwargs)


def _submit(client, token, status, text=None):
    payload = {"status": status}
    if text is not None:
        payload["feedback_text"] = text
    response = client.post(f"/api/parent/tasks/{token}/feedback", json=payload)
    assert response.status_code == 200, response.text
    return response


def test_overview_permissions_and_empty_class(
    client, teacher_headers, admin_headers, second_teacher
):
    own = client.get("/api/classes/cls_demo/overview", headers=teacher_headers)
    assert own.status_code == 200
    body = own.json()
    assert body["class_id"] == "cls_demo"
    assert body["activity_count"] == 0
    assert body["approved_activity_count"] == 0
    assert body["parent_task_count"] == 0
    assert body["task_status_distribution"] == {
        "not_viewed": 0,
        "done": 0,
        "partial": 0,
        "not_done": 0,
        "expired": 0,
        "revoked": 0,
    }
    assert body["recent_feedback"] == []

    admin = client.get("/api/classes/cls_demo/overview", headers=admin_headers)
    assert admin.status_code == 200

    teacher_b_headers = login_headers(client, "teacher_b", "demo-pass-123")
    forbidden = client.get(
        "/api/classes/cls_demo/overview", headers=teacher_b_headers
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "FORBIDDEN"

    other = client.get(
        "/api/classes/cls_other/overview", headers=teacher_b_headers
    )
    assert other.status_code == 200
    assert other.json()["parent_task_count"] == 0

    unauth = client.get("/api/classes/cls_demo/overview")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "AUTH_REQUIRED"

    missing = client.get(
        "/api/classes/cls_missing/overview", headers=teacher_headers
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CLASS_NOT_FOUND"


def test_overview_counts_distribution_and_priority(client, teacher_headers, app):
    # activities: 1 draft, 1 approved (with 6 tasks), 1 approved then archived
    draft = create_activity_via_api(client, teacher_headers, approve=False)
    approved = _approved(client, teacher_headers)
    archived = _approved(client, teacher_headers, theme="影子变变变", materials=["手电筒", "白色卡纸"])
    archived_resp = client.post(
        f"/api/activities/{archived['id']}/archive", headers=teacher_headers
    )
    assert archived_resp.status_code == 200

    tasks = []
    for _ in range(6):
        tasks.append(
            create_parent_task_via_api(client, teacher_headers, approved["id"])
        )
    t_not_viewed, t_done, t_partial, t_not_done, t_expired, t_revoked = tasks

    _submit(client, t_done["token"], "done", "完成")
    _submit(client, t_partial["token"], "partial", "部分")
    _submit(client, t_not_done["token"], "not_done", "没做")
    # Expired task also has feedback: expired must win over feedback status.
    _submit(client, t_expired["token"], "done", "过期前反馈")
    with app.state.session_factory() as db:
        expired_row = db.get(ParentTask, t_expired["task_id"])
        assert expired_row is not None
        expired_row.expires_at = (
            datetime.now(timezone.utc) - timedelta(minutes=5)
        ).replace(microsecond=0).isoformat()
        db.commit()
    # Revoked task also has feedback: revoked must win.
    _submit(client, t_revoked["token"], "partial", "撤销前反馈")
    revoked_resp = client.delete(
        f"/api/parent-tasks/{t_revoked['task_id']}", headers=teacher_headers
    )
    assert revoked_resp.status_code == 200

    response = client.get("/api/classes/cls_demo/overview", headers=teacher_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["activity_count"] == 3
    assert body["approved_activity_count"] == 1
    assert body["parent_task_count"] == 6
    distribution = body["task_status_distribution"]
    assert distribution == {
        "not_viewed": 1,
        "done": 1,
        "partial": 1,
        "not_done": 1,
        "expired": 1,
        "revoked": 1,
    }
    assert sum(distribution.values()) == body["parent_task_count"]

    # Admin read-only same org sees the same summary.
    admin = client.get(
        "/api/classes/cls_demo/overview",
        headers=login_headers(client, "admin_demo", "demo-admin-pass-123"),
    )
    assert admin.status_code == 200
    assert admin.json()["parent_task_count"] == 6

    # Overview is read-only and does not add audit logs.
    with app.state.session_factory() as db:
        before = db.scalar(select(func.count()).select_from(AuditLog))
    client.get("/api/classes/cls_demo/overview", headers=teacher_headers)
    with app.state.session_factory() as db:
        after = db.scalar(select(func.count()).select_from(AuditLog))
    assert after == before


def test_overview_recent_feedback_order_limit_and_fields(
    client, teacher_headers, app
):
    activity = _approved(client, teacher_headers)
    created_tokens = []
    for idx in range(11):
        task = create_parent_task_via_api(client, teacher_headers, activity["id"])
        _submit(client, task["token"], "done", f"反馈{idx + 1}")
        created_tokens.append(task)

    response = client.get("/api/classes/cls_demo/overview", headers=teacher_headers)
    assert response.status_code == 200
    body = response.json()
    items = body["recent_feedback"]
    assert len(items) == 10
    assert items[0]["feedback_text"] == "反馈11"
    assert items[-1]["feedback_text"] == "反馈2"
    allowed_keys = {
        "activity_id",
        "activity_title",
        "task_id",
        "status",
        "feedback_text",
        "created_at",
    }
    for item in items:
        assert set(item.keys()) == allowed_keys
        assert item["activity_id"] == activity["id"]
        assert item["activity_title"] == activity["title"]
        assert item["status"] == "done"
    text = response.text
    for forbidden in (
        "示范幼儿园",
        "中班A",
        "演示教师",
        "usr_teacher_demo",
        "org_demo",
        "child",
        "ranking",
        "diagnosis",
        "score",
        "token",
    ):
        assert forbidden not in text, forbidden


def test_overview_cross_org_admin_forbidden(client, app, teacher_headers):
    with app.state.session_factory() as db:
        from app.core.database import new_id
        from app.core.security import hash_password

        db.add(
            Organization(
                id="org_other", name="其他园", created_at=utc_now_iso()
            )
        )
        db.add(
            User(
                id=new_id("usr"),
                org_id="org_other",
                username="admin_other",
                password_hash=hash_password("demo-pass-123"),
                display_name="其他管理员",
                role="admin",
                created_at=utc_now_iso(),
            )
        )
        db.commit()
    other_admin = login_headers(client, "admin_other", "demo-pass-123")
    response = client.get("/api/classes/cls_demo/overview", headers=other_admin)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
