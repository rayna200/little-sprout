from __future__ import annotations

import json

from sqlalchemy import func, select

from app.models.db import (
    Activity,
    ActivityVersion,
    AuditLog,
    SafetyReview,
)
from tests.conftest import login_headers
from tests.helpers import make_content


def _generate_and_candidate(client, headers, *, class_id="cls_demo", theme="沉与浮", materials=None):
    materials = materials or ["透明水盆", "清水", "大块塑料积木"]
    response = client.post(
        "/api/activities/generate",
        headers=headers,
        json={"class_id": class_id, "theme": theme, "materials": materials},
    )
    assert response.status_code == 200, response.text
    return response.json()["candidates"][0]


def _save_activity(client, headers, *, candidate=None, class_id="cls_demo", theme="沉与浮"):
    if candidate is None:
        candidate = _generate_and_candidate(
            client, headers, class_id=class_id, theme=theme
        )
    response = client.post(
        "/api/activities",
        headers=headers,
        json={"class_id": class_id, "theme": theme, "candidate": candidate},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_save_draft_success_and_audit(client, teacher_headers):
    candidate = _generate_and_candidate(client, teacher_headers)
    saved = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": candidate},
    )
    assert saved.status_code == 201
    detail = saved.json()
    assert detail["status"] == "draft"
    assert detail["age_band"] == "4-5"
    assert detail["theme"] == "沉与浮"
    assert detail["current_version"]["version_no"] == 1
    assert detail["current_version"]["content"]["title"]
    assert detail["latest_safety_review"]["status"] == "passed"
    assert detail["latest_safety_review"]["warnings_acknowledged"] is False
    assert detail["latest_safety_review"]["engine_version"] == "safety-rules-v0.1"
    assert detail["parent_task_count"] == 0
    assert detail["approved_by"] is None
    assert "children" not in saved.text.lower()

    with client.app.state.session_factory() as db:
        audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "activity.create",
                AuditLog.resource_id == detail["id"],
            )
        )
        assert audit is not None


def test_save_forged_safety_review_ignored_and_blocked(client, teacher_headers):
    dangerous = make_content(
        "4-5",
        materials=["打火机", "大块积木", "清水"],
        steps=["用打火机点火", "观察", "分享"],
        sources=[
            "guide:3-6-science-inquiry",
            "guide:3-6-science-sink-float",
            "template:sink_float_45",
        ],
    )
    dangerous["safety_review"] = {
        "status": "passed",
        "warnings": [],
        "blocked_rules": [],
        "engine_version": "safety-rules-v0.1",
    }
    response = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": dangerous},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "SAFETY_BLOCKED"
    blocked_ids = {hit["rule_id"] for hit in body["error"]["details"]["blocked_rules"]}
    assert "SR-02" in blocked_ids
    with client.app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Activity)) == 0
        assert db.scalar(select(func.count()).select_from(ActivityVersion)) == 0
        assert db.scalar(select(func.count()).select_from(SafetyReview)) == 0
        assert (
            db.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "safety.blocked")
            )
            == 1
        )


def test_save_invalid_source_and_requires_adult_rejected(client, teacher_headers):
    forged_source = make_content(
        "4-5",
        sources=["template:does_not_exist"],
    )
    response = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": forged_source},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "SCHEMA_VALIDATION_FAILED"

    no_adult = make_content(
        "4-5",
        requires_adult=False,
        sources=[
            "guide:3-6-science-inquiry",
            "guide:3-6-science-sink-float",
            "template:sink_float_45",
        ],
    )
    response = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": no_adult},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "SCHEMA_VALIDATION_FAILED"
    with client.app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Activity)) == 0


def test_save_blocked_candidate_no_persistence(client, teacher_headers):
    dangerous = make_content(
        "4-5",
        materials=["漂白剂"],
        sources=[
            "guide:3-6-science-inquiry",
            "guide:3-6-science-sink-float",
            "template:sink_float_45",
        ],
    )
    response = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": dangerous},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "SAFETY_BLOCKED"
    with client.app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Activity)) == 0
        assert db.scalar(select(func.count()).select_from(ActivityVersion)) == 0
        assert db.scalar(select(func.count()).select_from(SafetyReview)) == 0


def test_list_detail_filters_pagination_and_read_permissions(
    client, teacher_headers, admin_headers, second_teacher
):
    first = _save_activity(client, teacher_headers, theme="沉与浮")
    second = _save_activity(client, teacher_headers, theme="影子变变变")

    teacher_b_headers = login_headers(client, "teacher_b", "demo-pass-123")
    third = _save_activity(
        client,
        teacher_b_headers,
        class_id="cls_other",
        theme="影子变变变",
    )

    own_list = client.get("/api/activities", headers=teacher_headers)
    assert own_list.status_code == 200
    own_body = own_list.json()
    assert own_body["total"] == 2
    assert {item["id"] for item in own_body["items"]} == {first["id"], second["id"]}

    filtered_theme = client.get(
        "/api/activities", headers=teacher_headers, params={"theme": "沉与浮"}
    )
    assert filtered_theme.json()["total"] == 1
    assert filtered_theme.json()["items"][0]["id"] == first["id"]

    filtered_status = client.get(
        "/api/activities", headers=teacher_headers, params={"status": "draft"}
    )
    assert filtered_status.json()["total"] == 2

    page = client.get(
        "/api/activities",
        headers=teacher_headers,
        params={"page": 1, "page_size": 1},
    )
    assert page.json()["total"] == 2
    assert len(page.json()["items"]) == 1
    page2 = client.get(
        "/api/activities",
        headers=teacher_headers,
        params={"page": 2, "page_size": 1},
    )
    assert len(page2.json()["items"]) == 1
    assert page.json()["items"][0]["id"] != page2.json()["items"][0]["id"]

    admin_list = client.get("/api/activities", headers=admin_headers)
    assert admin_list.status_code == 200
    assert admin_list.json()["total"] == 3
    admin_detail = client.get(
        f"/api/activities/{third['id']}", headers=admin_headers
    )
    assert admin_detail.status_code == 200

    forbidden_detail = client.get(
        f"/api/activities/{third['id']}", headers=teacher_headers
    )
    assert forbidden_detail.status_code == 403
    assert forbidden_detail.json()["error"]["code"] == "FORBIDDEN"
    assert "影子" not in forbidden_detail.text

    forbidden_list = client.get(
        "/api/activities", headers=teacher_headers, params={"class_id": "cls_other"}
    )
    assert forbidden_list.status_code == 403

    missing = client.get("/api/activities/act_missing", headers=teacher_headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ACTIVITY_NOT_FOUND"


def test_patch_creates_new_version_and_resets_warnings(
    client, teacher_headers
):
    saved = _save_activity(client, teacher_headers)
    activity_id = saved["id"]
    old_version_id = saved["current_version_id"]
    old_review_id = saved["latest_safety_review"]["id"]

    # Simulate an older acknowledged state; a new version must start unacknowledged.
    with client.app.state.session_factory() as db:
        review = db.get(SafetyReview, old_review_id)
        assert review is not None
        review.warnings_acknowledged = 1
        db.commit()

    updated = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"title": "沉与浮观察活动", "steps": ["先猜一猜", "轻轻放入观察", "说一说发现"]},
    )
    assert updated.status_code == 200, updated.text
    detail = updated.json()
    assert detail["title"] == "沉与浮观察活动"
    assert detail["current_version"]["version_no"] == 2
    assert detail["current_version_id"] != old_version_id
    assert detail["current_version"]["content"]["title"] == "沉与浮观察活动"
    assert detail["latest_safety_review"]["id"] != old_review_id
    assert detail["latest_safety_review"]["warnings_acknowledged"] is False
    assert detail["status"] == "draft"

    with client.app.state.session_factory() as db:
        versions = db.scalars(
            select(ActivityVersion).where(ActivityVersion.activity_id == activity_id)
        ).all()
        assert {v.version_no for v in versions} == {1, 2}
        old_review = db.get(SafetyReview, old_review_id)
        assert old_review is not None and old_review.warnings_acknowledged == 1
        audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "activity.update",
                AuditLog.resource_id == activity_id,
            )
        )
        assert audit is not None


def test_patch_blocked_and_invalid_do_not_create_version(client, teacher_headers):
    saved = _save_activity(client, teacher_headers)
    activity_id = saved["id"]

    blocked = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"steps": ["用打火机点火", "观察", "分享"]},
    )
    assert blocked.status_code == 422
    assert blocked.json()["error"]["code"] == "SAFETY_BLOCKED"
    assert "SR-02" in {
        hit["rule_id"]
        for hit in blocked.json()["error"]["details"]["blocked_rules"]
    }

    too_many_steps = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"steps": ["1", "2", "3", "4", "5"]},
    )
    assert too_many_steps.status_code == 422
    assert too_many_steps.json()["error"]["code"] == "SAFETY_BLOCKED"

    invalid = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"title": "x" * 41},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "SCHEMA_VALIDATION_FAILED"

    detail = client.get(f"/api/activities/{activity_id}", headers=teacher_headers)
    assert detail.json()["current_version"]["version_no"] == 1
    with client.app.state.session_factory() as db:
        versions = db.scalars(
            select(ActivityVersion).where(ActivityVersion.activity_id == activity_id)
        ).all()
        assert len(versions) == 1


def test_patch_protected_fields_rejected(client, teacher_headers):
    saved = _save_activity(client, teacher_headers)
    activity_id = saved["id"]
    protected_payloads = [
        {"theme": "影子变变变"},
        {"class_id": "cls_other"},
        {"age_band": "5-6"},
        {"status": "approved"},
        {"current_version_id": "ver_x"},
        {"sources": ["template:sink_float_45"]},
    ]
    for payload in protected_payloads:
        response = client.patch(
            f"/api/activities/{activity_id}",
            headers=teacher_headers,
            json=payload,
        )
        assert response.status_code == 400, (payload, response.text)
        assert response.json()["error"]["code"] == "INVALID_INPUT"

    false_adult = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"requires_adult": False},
    )
    assert false_adult.status_code == 422
    assert false_adult.json()["error"]["code"] == "SCHEMA_VALIDATION_FAILED"

    detail = client.get(f"/api/activities/{activity_id}", headers=teacher_headers)
    assert detail.json()["current_version"]["version_no"] == 1


def test_func01_approve_warnings_and_immutability_and_archive(
    client, teacher_headers
):
    saved = _save_activity(client, teacher_headers)
    activity_id = saved["id"]
    assert saved["latest_safety_review"]["warnings"]
    assert saved["current_version"]["version_no"] == 1

    not_ack = client.post(
        f"/api/activities/{activity_id}/approve",
        headers=teacher_headers,
        json={},
    )
    assert not_ack.status_code == 409
    assert not_ack.json()["error"]["code"] == "WARNINGS_NOT_ACKNOWLEDGED"
    assert not_ack.json()["error"]["details"]["warnings"]
    still_draft = client.get(
        f"/api/activities/{activity_id}", headers=teacher_headers
    )
    assert still_draft.json()["status"] == "draft"

    approved = client.post(
        f"/api/activities/{activity_id}/approve",
        headers=teacher_headers,
        json={"warnings_acknowledged": True},
    )
    assert approved.status_code == 200
    approved_body = approved.json()
    assert approved_body["status"] == "approved"
    assert approved_body["approved_by"] == "usr_teacher_demo"
    assert approved_body["approved_at"]
    assert approved_body["latest_safety_review"]["warnings_acknowledged"] is True

    # ACL-04: approved activity is immutable.
    patch = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"title": "不可修改"},
    )
    assert patch.status_code == 409
    assert patch.json()["error"]["code"] == "ACTIVITY_IMMUTABLE"
    again = client.post(
        f"/api/activities/{activity_id}/approve",
        headers=teacher_headers,
        json={"warnings_acknowledged": True},
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "ACTIVITY_IMMUTABLE"

    archived = client.post(
        f"/api/activities/{activity_id}/archive", headers=teacher_headers
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["archived_by"] == "usr_teacher_demo"
    assert archived.json()["archived_at"]

    patch_archived = client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"title": "归档后修改"},
    )
    assert patch_archived.status_code == 409
    assert patch_archived.json()["error"]["code"] == "ACTIVITY_IMMUTABLE"
    approve_archived = client.post(
        f"/api/activities/{activity_id}/approve",
        headers=teacher_headers,
        json={"warnings_acknowledged": True},
    )
    assert approve_archived.status_code == 409
    archive_again = client.post(
        f"/api/activities/{activity_id}/archive", headers=teacher_headers
    )
    assert archive_again.status_code == 409


def test_archive_draft_and_approve_requires_passed_review(
    client, teacher_headers
):
    saved = _save_activity(client, teacher_headers)

    # Approve fails when the latest review is blocked.
    blocked_saved = _save_activity(client, teacher_headers)
    with client.app.state.session_factory() as db:
        review = db.get(
            SafetyReview, blocked_saved["latest_safety_review"]["id"]
        )
        assert review is not None
        review.status = "blocked"
        db.commit()
    response = client.post(
        f"/api/activities/{blocked_saved['id']}/approve",
        headers=teacher_headers,
        json={"warnings_acknowledged": True},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ACTIVITY_NOT_APPROVED"

    draft_id = saved["id"]
    archived = client.post(
        f"/api/activities/{draft_id}/archive", headers=teacher_headers
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["archived_by"] == "usr_teacher_demo"
    assert archived.json()["approved_by"] is None


def test_activity_write_audits_and_anonymous_fields(client, teacher_headers):
    saved = _save_activity(client, teacher_headers)
    activity_id = saved["id"]
    client.patch(
        f"/api/activities/{activity_id}",
        headers=teacher_headers,
        json={"title": "修改后的标题"},
    )
    client.post(
        f"/api/activities/{activity_id}/approve",
        headers=teacher_headers,
        json={"warnings_acknowledged": True},
    )
    client.post(f"/api/activities/{activity_id}/archive", headers=teacher_headers)

    with client.app.state.session_factory() as db:
        audits = db.scalars(select(AuditLog)).all()
        actions = {audit.action for audit in audits}
        assert {
            "auth.login",
            "activity.generate",
            "activity.create",
            "activity.update",
            "activity.approve",
            "activity.archive",
        }.issubset(actions)
        for audit in audits:
            metadata = audit.metadata_json
            assert "demo-pass-123" not in metadata
            assert "你是 LittleSprout 的教师助手" not in metadata
            assert "notes" not in metadata.lower()

    detail = client.get(f"/api/activities/{activity_id}", headers=teacher_headers)
    body_text = detail.text.lower()
    for forbidden in ("child", "children", "diagnosis", "ranking", "score"):
        assert forbidden not in body_text
