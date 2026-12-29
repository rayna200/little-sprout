from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import new_id, utc_now_iso
from app.core.security import hash_password
from app.models.db import AuditLog, Organization, User
from tests.conftest import login_headers
from tests.helpers import (
    SINK_SOURCES,
    create_activity_via_api,
    create_parent_task_via_api,
    make_content,
)


def _create_other_org_admin(app, *, org_id="org_other", username="admin_other"):
    with app.state.session_factory() as db:
        db.add(
            Organization(id=org_id, name="其他园", created_at=utc_now_iso())
        )
        db.add(
            User(
                id=new_id("usr"),
                org_id=org_id,
                username=username,
                password_hash=hash_password("demo-pass-123"),
                display_name="其他管理员",
                role="admin",
                created_at=utc_now_iso(),
            )
        )
        db.commit()


def test_admin_endpoints_permissions(client, teacher_headers, admin_headers):
    paths = [
        "/api/admin/overview",
        "/api/admin/audit-logs",
        "/api/admin/safety-rules",
        "/api/admin/content-sources",
        "/api/admin/eval-runs",
    ]
    for path in paths:
        unauth = client.get(path)
        assert unauth.status_code == 401, path
        assert unauth.json()["error"]["code"] == "AUTH_REQUIRED"
        teacher = client.get(path, headers=teacher_headers)
        assert teacher.status_code == 403, path
        assert teacher.json()["error"]["code"] == "FORBIDDEN"
        admin = client.get(path, headers=admin_headers)
        assert admin.status_code == 200, (path, admin.text)


def test_admin_overview_counts_recent_blocks_and_org_isolation(
    client, teacher_headers, admin_headers, app
):
    activity = create_activity_via_api(client, teacher_headers, approve=True)
    task = create_parent_task_via_api(client, teacher_headers, activity["id"])
    feedback = client.post(
        f"/api/parent/tasks/{task['token']}/feedback",
        json={"status": "done", "feedback_text": "已完成"},
    )
    assert feedback.status_code == 200

    dangerous = make_content(
        "4-5",
        materials=["打火机", "大块积木"],
        steps=["用打火机点火", "观察", "分享"],
        sources=SINK_SOURCES,
    )
    blocked = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": dangerous},
    )
    assert blocked.status_code == 422

    overview = client.get("/api/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    body = overview.json()
    assert body["org_id"] == "org_demo"
    assert body["counts"] == {
        "classes": 1,
        "teachers": 1,
        "activities": 1,
        "approved_activities": 1,
        "parent_tasks": 1,
        "feedbacks": 1,
    }
    assert body["recent_safety_blocks"]
    block = body["recent_safety_blocks"][0]
    assert block["action"] == "safety.blocked"
    assert "SR-02" in block["metadata"]["rule_ids"]
    assert task["token"] not in overview.text
    assert "demo-pass-123" not in overview.text

    _create_other_org_admin(app)
    other_admin = login_headers(client, "admin_other", "demo-pass-123")
    other_overview = client.get("/api/admin/overview", headers=other_admin)
    assert other_overview.status_code == 200
    assert other_overview.json()["counts"] == {
        "classes": 0,
        "teachers": 0,
        "activities": 0,
        "approved_activities": 0,
        "parent_tasks": 0,
        "feedbacks": 0,
    }
    assert other_overview.json()["recent_safety_blocks"] == []


def test_admin_audit_logs_filters_pagination_time_and_isolation(
    client, teacher_headers, admin_headers, app
):
    activity = create_activity_via_api(client, teacher_headers, approve=True)
    task = create_parent_task_via_api(client, teacher_headers, activity["id"])
    client.post(
        f"/api/parent/tasks/{task['token']}/feedback",
        json={"status": "partial", "feedback_text": "部分完成"},
    )

    all_logs = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"page_size": 100},
    )
    assert all_logs.status_code == 200
    body = all_logs.json()
    assert body["total"] >= 5
    assert set(body.keys()) == {"items", "page", "page_size", "total"}
    assert body["items"][0]["created_at"] >= body["items"][-1]["created_at"]
    assert isinstance(body["items"][0]["metadata"], dict)
    assert task["token"] not in all_logs.text
    assert "演示教师" not in all_logs.text

    filtered = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"action": "parent_task.create"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["action"] == "parent_task.create"
    assert filtered.json()["items"][0]["resource_id"] == task["task_id"]

    by_type = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"resource_type": "parent_task"},
    )
    assert by_type.status_code == 200
    actions = {item["action"] for item in by_type.json()["items"]}
    assert {"parent_task.create", "parent_feedback.submit"}.issubset(actions)

    page1 = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"page": 1, "page_size": 1},
    )
    page2 = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"page": 2, "page_size": 1},
    )
    assert len(page1.json()["items"]) == 1
    assert len(page2.json()["items"]) == 1
    assert page1.json()["items"][0]["id"] != page2.json()["items"][0]["id"]
    assert page1.json()["total"] == body["total"]

    now = datetime.now(timezone.utc)
    future = (now + timedelta(days=1)).isoformat()
    past = (now - timedelta(days=1)).isoformat()
    in_range = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"start_time": past, "end_time": future, "page_size": 100},
    )
    assert in_range.status_code == 200
    assert in_range.json()["total"] == body["total"]
    none = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"start_time": future},
    )
    assert none.status_code == 200
    assert none.json()["total"] == 0

    bad_time = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"start_time": "not-a-date"},
    )
    assert bad_time.status_code == 400
    assert bad_time.json()["error"]["code"] == "INVALID_INPUT"
    bad_range = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"start_time": future, "end_time": past},
    )
    assert bad_range.status_code == 400
    assert bad_range.json()["error"]["code"] == "INVALID_INPUT"
    bad_page = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"page": 0},
    )
    assert bad_page.status_code == 400

    _create_other_org_admin(app)
    other_admin = login_headers(client, "admin_other", "demo-pass-123")
    other_filtered = client.get(
        "/api/admin/audit-logs",
        headers=other_admin,
        params={"action": "parent_task.create"},
    )
    assert other_filtered.status_code == 200
    assert other_filtered.json()["total"] == 0


def test_admin_safety_rules_and_content_sources(client, admin_headers):
    rules = client.get("/api/admin/safety-rules", headers=admin_headers)
    assert rules.status_code == 200
    body = rules.json()
    assert body["engine_version"] == "safety-rules-v0.1"
    assert len(body["hard_blocks"]) == 12
    assert len(body["warnings"]) == 6
    assert len(body["content_redlines"]) == 6
    assert body["hard_blocks"][0]["id"] == "SR-01"
    assert set(body["age_gate"]["bands"]) == {"3-4", "4-5", "5-6"}
    assert body["age_gate"]["bands"]["3-4"] == {
        "min_steps": 1,
        "max_steps": 2,
        "min_minutes": 8,
        "max_minutes": 12,
    }
    assert body["age_gate"]["bands"]["5-6"]["max_minutes"] == 20

    sources = client.get("/api/admin/content-sources", headers=admin_headers)
    assert sources.status_code == 200
    content = sources.json()
    assert content["content_version"] == "content-v1"
    assert len(content["templates"]) == 12
    assert len(content["guidelines"]) == 5
    template = content["templates"][0]
    assert template["source_id"].startswith("template:")
    assert template["status"] == "draft"
    assert template["age_band"] in {"3-4", "4-5", "5-6"}
    guideline = content["guidelines"][0]
    assert guideline["source_id"].startswith("guide:")
    assert {
        "source_id",
        "id",
        "title",
        "issuer",
        "year",
        "document_no",
        "tags",
        "url",
        "license_note",
    }.issubset(guideline.keys())
    assert "excerpt" not in guideline
    assert "演示教师" not in sources.text
    assert "demo-pass-123" not in sources.text
