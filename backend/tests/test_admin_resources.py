from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import new_id, utc_now_iso
from app.core.security import hash_password
from app.models.db import (
    Activity,
    AuditLog,
    Organization,
    ParentFeedback,
    ParentTask,
    Resource,
    User,
)
from tests.conftest import (
    CONTENT_DIR,
    login_headers,
    make_settings,
)


def _create(client, headers, **overrides):
    payload = {
        "category": "guideline_excerpt",
        "title": "沉浮指南摘录",
        "summary": "指南短摘录",
        "body": "引导幼儿观察物体在水中的沉浮现象。",
        "age_band": "4-5",
        "theme": "沉与浮",
        "tags": ["指南", "科学"],
        "source_note": "演示草稿待教研复核",
    }
    payload.update(overrides)
    return client.post("/api/admin/resources", headers=headers, json=payload)


def _create_ok(client, headers, **overrides):
    response = _create(client, headers, **overrides)
    assert response.status_code == 201, response.text
    return response.json()


def _other_org_admin(app, org_id="org_other", username="admin_other"):
    with app.state.session_factory() as db:
        db.add(Organization(id=org_id, name="其他园", created_at=utc_now_iso()))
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


def _audit_count(client, action=None):
    with client.app.state.session_factory() as db:
        stmt = select(func.count()).select_from(AuditLog)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        return int(db.scalar(stmt) or 0)


def test_resource_permissions_org_isolation_and_gateway_errors(
    client, admin_headers, teacher_headers, app
):
    for method, url, kwargs in [
        ("get", "/api/admin/resources", {}),
        ("post", "/api/admin/resources", {"json": {"category": "reference", "title": "x", "body": "y"}}),
        ("get", "/api/admin/resources/export", {}),
        ("post", "/api/admin/resources/import", {"json": {"format_version": 1, "resources": []}}),
    ]:
        response = getattr(client, method)(url, **kwargs)
        assert response.status_code == 401, (method, url)
        assert response.json()["error"]["code"] == "AUTH_REQUIRED"
        assert response.headers.get("x-request-id") == response.json()["request_id"]
        teacher = getattr(client, method)(url, headers=teacher_headers, **kwargs)
        assert teacher.status_code == 403, (method, url)
        assert teacher.json()["error"]["code"] == "FORBIDDEN"

    created = _create_ok(client, admin_headers)
    assert created["status"] == "draft"
    assert created["version"] == 1
    assert created["org_id"] == "org_demo"
    assert created["created_by"] == "usr_admin_demo"

    _other_org_admin(app)
    other = login_headers(client, "admin_other", "demo-pass-123")
    assert client.get("/api/admin/resources", headers=other).json()["total"] == 0
    for method, path, kwargs in [
        ("get", f"/api/admin/resources/{created['id']}", {}),
        ("patch", f"/api/admin/resources/{created['id']}", {"json": {"title": "越权"}}),
        ("post", f"/api/admin/resources/{created['id']}/review", {}),
        ("post", f"/api/admin/resources/{created['id']}/archive", {}),
    ]:
        response = getattr(client, method)(path, headers=other, **kwargs)
        assert response.status_code == 404, (method, path)
        assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
    other_export = client.get("/api/admin/resources/export", headers=other)
    assert other_export.status_code == 200
    assert other_export.json()["resources"] == []

    bad_category = client.post(
        "/api/admin/resources",
        headers=admin_headers,
        json={"category": "safety_rule", "title": "x", "body": "y"},
    )
    assert bad_category.status_code == 400
    body = bad_category.json()
    assert body["error"]["code"] == "INVALID_INPUT"
    assert body["request_id"]


def test_create_resource_validation_and_audit(client, admin_headers, app):
    templates_before = (CONTENT_DIR / "templates" / "activity_templates.yaml").read_bytes()
    created = _create_ok(client, admin_headers)
    assert set(created.keys()) == {
        "id",
        "org_id",
        "category",
        "title",
        "summary",
        "body",
        "url",
        "age_band",
        "theme",
        "tags",
        "source_note",
        "status",
        "version",
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
        "archived_at",
    }
    assert created["id"].startswith("res_")
    assert created["tags"] == ["指南", "科学"]
    assert created["archived_at"] is None

    template = _create_ok(
        client,
        admin_headers,
        category="activity_template",
        title="磁铁模板",
        body="用大号磁力棒测试并分类。",
        age_band="5-6",
        theme="磁铁吸什么",
        tags=["模板"],
    )
    assert template["category"] == "activity_template"

    ref_url = _create_ok(
        client,
        admin_headers,
        category="reference",
        title="指南原文链接",
        body=None,
        url="https://example.com/guide",
        age_band=None,
        theme=None,
        tags=[],
    )
    assert ref_url["url"] == "https://example.com/guide"
    ref_text = _create_ok(
        client,
        admin_headers,
        category="reference",
        title="参考文本",
        body="参考资料正文",
        url=None,
    )
    assert ref_text["body"] == "参考资料正文"

    with app.state.session_factory() as db:
        audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "resource.create",
                AuditLog.resource_id == created["id"],
            )
        )
        assert audit is not None
        assert audit.actor_id == "usr_admin_demo"
        assert audit.org_id == "org_demo"
        assert audit.resource_type == "resource"
        metadata = audit.metadata_json
        assert created["body"] not in metadata
        assert "沉浮指南摘录" not in metadata
        assert "resource" not in metadata  # metadata stores category/version/status only

    invalid_payloads = [
        {"category": "safety_rule", "title": "x", "body": "y"},
        {"category": "guideline_excerpt", "title": "x"},
        {"category": "guideline_excerpt", "title": "x", "body": "   "},
        {"category": "activity_template", "title": "x", "body": ""},
        {"category": "reference", "title": "x"},
        {"category": "reference", "title": "x", "url": "ftp://example.com"},
        {"category": "reference", "title": "x", "url": "not-a-url"},
        {"category": "reference", "title": "", "body": "y"},
        {"category": "reference", "title": "x" * 201, "body": "y"},
        {"category": "reference", "title": "x", "body": "y", "summary": "s" * 501},
        {"category": "reference", "title": "x", "body": "b" * 5001},
        {"category": "reference", "title": "x", "body": "y", "theme": "t" * 51},
        {"category": "reference", "title": "x", "body": "y", "source_note": "n" * 501},
        {"category": "reference", "title": "x", "body": "y", "tags": ["t"] * 21},
        {"category": "reference", "title": "x", "body": "y", "tags": ["t" * 31]},
        {"category": "reference", "title": "x", "body": "y", "tags": [" "]},
        {"category": "reference", "title": "x", "body": "y", "extra": "bad"},
    ]
    with app.state.session_factory() as db:
        before = db.scalar(select(func.count()).select_from(Resource))
    for payload in invalid_payloads:
        response = client.post(
            "/api/admin/resources", headers=admin_headers, json=payload
        )
        assert response.status_code == 400, payload
        assert response.json()["error"]["code"] == "INVALID_INPUT"
    with app.state.session_factory() as db:
        after = db.scalar(select(func.count()).select_from(Resource))
    assert after == before
    assert (
        CONTENT_DIR / "templates" / "activity_templates.yaml"
    ).read_bytes() == templates_before


def test_list_search_filter_pagination_archived_and_no_audit(
    client, admin_headers, app
):
    first = _create_ok(client, admin_headers)
    second = _create_ok(
        client,
        admin_headers,
        category="activity_template",
        title="磁铁模板",
        summary=None,
        body="用大号磁力棒测试",
        age_band="5-6",
        theme="磁铁吸什么",
        tags=["磁铁"],
    )
    third = _create_ok(
        client,
        admin_headers,
        category="reference",
        title="Color 参考",
        summary=None,
        body="英文 color 参考文本",
        age_band="3-4",
        theme="颜色变变变",
        tags=["参考"],
    )
    archived = _create_ok(
        client,
        admin_headers,
        category="reference",
        title="待归档参考",
        summary=None,
        body="将被归档",
        tags=["归档"],
    )
    assert client.post(
        f"/api/admin/resources/{archived['id']}/archive", headers=admin_headers
    ).status_code == 200

    default_list = client.get(
        "/api/admin/resources", headers=admin_headers, params={"page_size": 100}
    )
    assert default_list.status_code == 200
    assert default_list.json()["total"] == 3
    ids = {item["id"] for item in default_list.json()["items"]}
    assert ids == {first["id"], second["id"], third["id"]}

    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources", headers=admin_headers, params={"q": "沉浮"}
        ).json()["items"]
    } == {first["id"]}
    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources", headers=admin_headers, params={"q": "COLOR"}
        ).json()["items"]
    } == {third["id"]}
    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources", headers=admin_headers, params={"q": "指南"}
        ).json()["items"]
    } == {first["id"]}
    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources",
            headers=admin_headers,
            params={"category": "activity_template"},
        ).json()["items"]
    } == {second["id"]}
    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources",
            headers=admin_headers,
            params={"age_band": "3-4"},
        ).json()["items"]
    } == {third["id"]}
    assert {
        item["id"]
        for item in client.get(
            "/api/admin/resources",
            headers=admin_headers,
            params={"theme": "磁铁吸什么"},
        ).json()["items"]
    } == {second["id"]}

    client.post(
        f"/api/admin/resources/{first['id']}/review", headers=admin_headers
    )
    reviewed = client.get(
        "/api/admin/resources",
        headers=admin_headers,
        params={"status": "reviewed"},
    )
    assert {item["id"] for item in reviewed.json()["items"]} == {first["id"]}

    archived_only = client.get(
        "/api/admin/resources",
        headers=admin_headers,
        params={"status": "archived"},
    )
    assert {item["id"] for item in archived_only.json()["items"]} == {archived["id"]}
    with_archived = client.get(
        "/api/admin/resources",
        headers=admin_headers,
        params={"include_archived": True, "page_size": 100},
    )
    assert with_archived.json()["total"] == 4

    page1 = client.get(
        "/api/admin/resources",
        headers=admin_headers,
        params={"page": 1, "page_size": 1},
    )
    page2 = client.get(
        "/api/admin/resources",
        headers=admin_headers,
        params={"page": 2, "page_size": 1},
    )
    assert len(page1.json()["items"]) == 1
    assert len(page2.json()["items"]) == 1
    assert page1.json()["total"] == 3
    assert page1.json()["items"][0]["id"] != page2.json()["items"][0]["id"]

    for bad_params in (
        {"category": "bad"},
        {"age_band": "2-3"},
        {"status": "bad"},
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
    ):
        response = client.get(
            "/api/admin/resources", headers=admin_headers, params=bad_params
        )
        assert response.status_code == 400, bad_params

    assert client.get(
        f"/api/admin/resources/{third['id']}", headers=admin_headers
    ).status_code == 200
    missing = client.get(
        "/api/admin/resources/res_missing", headers=admin_headers
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "RESOURCE_NOT_FOUND"

    with app.state.session_factory() as db:
        before = db.scalar(select(func.count()).select_from(AuditLog))
    client.get("/api/admin/resources", headers=admin_headers)
    client.get(f"/api/admin/resources/{third['id']}", headers=admin_headers)
    client.get("/api/admin/resources/export", headers=admin_headers)
    with app.state.session_factory() as db:
        after = db.scalar(select(func.count()).select_from(AuditLog))
    assert after == before


def test_update_version_reset_review_archive_and_immutability(
    client, admin_headers, app
):
    created = _create_ok(client, admin_headers)
    resource_id = created["id"]

    updated = client.patch(
        f"/api/admin/resources/{resource_id}",
        headers=admin_headers,
        json={
            "title": "更新后的指南",
            "body": "更新正文 SENTINEL_BODY",
            "tags": ["新标签", "科学"],
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "更新后的指南"
    assert body["version"] == 2
    assert body["status"] == "draft"
    assert body["tags"] == ["新标签", "科学"]

    reviewed = client.post(
        f"/api/admin/resources/{resource_id}/review", headers=admin_headers
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "reviewed"
    assert reviewed.json()["version"] == 2
    assert client.post(
        f"/api/admin/resources/{resource_id}/review", headers=admin_headers
    ).status_code == 409

    edited_reviewed = client.patch(
        f"/api/admin/resources/{resource_id}",
        headers=admin_headers,
        json={"body": "再次更新正文"},
    )
    assert edited_reviewed.status_code == 200
    assert edited_reviewed.json()["status"] == "draft"
    assert edited_reviewed.json()["version"] == 3

    assert client.patch(
        f"/api/admin/resources/{resource_id}",
        headers=admin_headers,
        json={},
    ).status_code == 400
    assert client.patch(
        f"/api/admin/resources/{resource_id}",
        headers=admin_headers,
        json={"body": None},
    ).status_code == 400

    reviewed2 = client.post(
        f"/api/admin/resources/{resource_id}/review", headers=admin_headers
    )
    assert reviewed2.status_code == 200
    archived = client.post(
        f"/api/admin/resources/{resource_id}/archive", headers=admin_headers
    )
    assert archived.status_code == 200
    archived_body = archived.json()
    assert archived_body["status"] == "archived"
    assert archived_body["archived_at"]
    assert archived_body["version"] == 3

    for method, path, kwargs in [
        ("patch", f"/api/admin/resources/{resource_id}", {"json": {"title": "x"}}),
        ("post", f"/api/admin/resources/{resource_id}/review", {}),
        ("post", f"/api/admin/resources/{resource_id}/archive", {}),
    ]:
        response = getattr(client, method)(path, headers=admin_headers, **kwargs)
        assert response.status_code == 409, (method, path)
        assert response.json()["error"]["code"] == "RESOURCE_IMMUTABLE"

    with app.state.session_factory() as db:
        actions = {
            audit.action
            for audit in db.scalars(select(AuditLog)).all()
        }
        assert {
            "resource.create",
            "resource.update",
            "resource.review",
            "resource.archive",
        }.issubset(actions)
        updates = db.scalars(
            select(AuditLog).where(AuditLog.action == "resource.update")
        ).all()
        assert updates
        for audit in updates:
            assert "SENTINEL_BODY" not in audit.metadata_json
            assert "更新后的指南" not in audit.metadata_json


def test_export_import_roundtrip_validation_and_audit(
    client, admin_headers, app
):
    first = _create_ok(client, admin_headers)
    second = _create_ok(
        client,
        admin_headers,
        category="activity_template",
        title="磁铁模板",
        body="用大号磁力棒测试",
        age_band="5-6",
        theme="磁铁吸什么",
        tags=["磁铁"],
    )
    archived = _create_ok(
        client,
        admin_headers,
        category="reference",
        title="归档参考",
        body="归档内容",
        tags=[],
    )
    client.post(
        f"/api/admin/resources/{archived['id']}/archive", headers=admin_headers
    )

    exported = client.get("/api/admin/resources/export", headers=admin_headers)
    assert exported.status_code == 200
    export_data = exported.json()
    assert export_data["format_version"] == 1
    assert export_data["exported_at"]
    assert len(export_data["resources"]) == 2
    assert {item["title"] for item in export_data["resources"]} == {
        first["title"],
        second["title"],
    }
    for item in export_data["resources"]:
        assert "id" not in item
        assert "org_id" not in item
        assert "archived_at" not in item
        assert item["status"] == "draft"
        assert item["version"] == 1

    exported_all = client.get(
        "/api/admin/resources/export",
        headers=admin_headers,
        params={"include_archived": True},
    )
    assert len(exported_all.json()["resources"]) == 3
    archived_items = [
        item
        for item in exported_all.json()["resources"]
        if item["title"] == "归档参考"
    ]
    assert archived_items and archived_items[0]["archived_at"]

    with app.state.session_factory() as db:
        before_count = db.scalar(select(func.count()).select_from(Resource))
    imported = client.post(
        "/api/admin/resources/import",
        headers=admin_headers,
        json={
            "format_version": 1,
            "resources": export_data["resources"],
        },
    )
    assert imported.status_code == 201
    import_body = imported.json()
    assert import_body["imported"] == 2
    assert len(import_body["resource_ids"]) == 2
    assert first["id"] not in import_body["resource_ids"]
    with app.state.session_factory() as db:
        after_count = db.scalar(select(func.count()).select_from(Resource))
        assert after_count == before_count + 2
        for rid in import_body["resource_ids"]:
            resource = db.get(Resource, rid)
            assert resource is not None
            assert resource.status == "draft"
            assert resource.version == 1
            assert resource.org_id == "org_demo"
        original = db.get(Resource, first["id"])
        assert original is not None and original.version == 1
        audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "resource.import",
                AuditLog.actor_id == "usr_admin_demo",
            )
        )
        assert audit is not None
        assert audit.resource_id is None
        assert "imported" in audit.metadata_json

    invalid_imports = [
        {"format_version": 2, "resources": []},
        {
            "format_version": 1,
            "resources": [{"category": "guideline_excerpt", "title": "缺正文"}],
        },
        {
            "format_version": 1,
            "resources": [
                {
                    "category": "reference",
                    "title": "ok",
                    "body": "ok",
                },
                {
                    "category": "reference",
                    "title": "bad",
                    "body": "ok",
                    "unknown": "x",
                },
            ],
        },
        {
            "format_version": 1,
            "resources": [
                {"category": "reference", "title": f"t{i}", "body": "b"}
                for i in range(101)
            ],
        },
    ]
    with app.state.session_factory() as db:
        before_invalid = db.scalar(select(func.count()).select_from(Resource))
    for payload in invalid_imports:
        response = client.post(
            "/api/admin/resources/import", headers=admin_headers, json=payload
        )
        assert response.status_code == 400, payload
        assert response.json()["error"]["code"] == "INVALID_INPUT"
    with app.state.session_factory() as db:
        after_invalid = db.scalar(select(func.count()).select_from(Resource))
    assert after_invalid == before_invalid


def test_resource_write_rate_limit_via_gateway(app_factory):
    app = app_factory(
        admin_resource_rate_limit_requests=2,
        admin_resource_rate_limit_window_seconds=60,
    )
    client = TestClient(app)
    admin = login_headers(client, "admin_demo", "demo-admin-pass-123")
    first = _create(client, admin, title="限流1")
    assert first.status_code == 201
    second = _create(client, admin, title="限流2")
    assert second.status_code == 201
    third = _create(client, admin, title="限流3")
    assert third.status_code == 429
    body = third.json()
    assert body["error"]["code"] == "RATE_LIMITED"
    assert body["request_id"]
    # Read endpoints are not subject to the write limiter.
    assert client.get("/api/admin/resources", headers=admin).status_code == 200
    # Rate-limited writes do not create rows.
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Resource)) == 2


def test_readonly_boundaries_and_content_isolation(
    client, admin_headers, teacher_headers, app
):
    content_before = {
        path.name: path.read_bytes()
        for path in (CONTENT_DIR / "templates").glob("*.yaml")
    }
    with app.state.session_factory() as db:
        activity_before = db.scalar(select(func.count()).select_from(Activity))
        task_before = db.scalar(select(func.count()).select_from(ParentTask))
        feedback_before = db.scalar(
            select(func.count()).select_from(ParentFeedback)
        )

    assert client.get("/api/admin/safety-rules", headers=admin_headers).status_code == 200
    for method in ("post", "patch", "delete"):
        kwargs = {"json": {"rule": "change"}} if method != "delete" else {}
        response = getattr(client, method)(
            "/api/admin/safety-rules",
            headers=admin_headers,
            **kwargs,
        )
        assert response.status_code == 405, method
        assert response.json()["error"]["code"] == "INVALID_INPUT"
    for method, path in [
        ("post", "/api/admin/audit-logs"),
        ("patch", "/api/admin/audit-logs"),
        ("post", "/api/admin/overview"),
    ]:
        response = getattr(client, method)(path, headers=admin_headers)
        assert response.status_code == 405, path

    for category in ("safety_rule", "activity", "parent_feedback"):
        response = client.post(
            "/api/admin/resources",
            headers=admin_headers,
            json={"category": category, "title": "x", "body": "y"},
        )
        assert response.status_code == 400

    created = _create_ok(client, admin_headers)
    client.patch(
        f"/api/admin/resources/{created['id']}",
        headers=admin_headers,
        json={"title": "改名"},
    )
    client.post(
        f"/api/admin/resources/{created['id']}/review", headers=admin_headers
    )
    client.post(
        f"/api/admin/resources/{created['id']}/archive", headers=admin_headers
    )
    assert content_before == {
        path.name: path.read_bytes()
        for path in (CONTENT_DIR / "templates").glob("*.yaml")
    }
    with app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Activity)) == activity_before
        assert db.scalar(select(func.count()).select_from(ParentTask)) == task_before
        assert db.scalar(select(func.count()).select_from(ParentFeedback)) == feedback_before

    # Admin audit log endpoint sees resource audit summaries without resource body.
    resource = _create_ok(
        client, admin_headers, title="审计正文测试", body="AUDIT_BODY_SENTINEL"
    )
    audit_logs = client.get(
        "/api/admin/audit-logs",
        headers=admin_headers,
        params={"action": "resource.create"},
    )
    assert audit_logs.status_code == 200
    assert "AUDIT_BODY_SENTINEL" not in audit_logs.text
    assert any(
        item["resource_id"] == resource["id"] for item in audit_logs.json()["items"]
    )
