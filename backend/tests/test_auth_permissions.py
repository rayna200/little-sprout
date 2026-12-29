from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.core.database import utc_now_iso
from app.models.db import Classroom, User
from tests.conftest import TEST_JWT_SECRET, login_headers


def test_teacher_login_and_me(client):
    response = client.post(
        "/api/auth/login",
        json={"username": "teacher_demo", "password": "demo-pass-123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    user = body["user"]
    assert user["username"] == "teacher_demo"
    assert user["role"] == "teacher"
    assert user["org_id"] == "org_demo"
    assert "password_hash" not in response.text
    assert "password" not in user

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]
    assert me.json()["role"] == "teacher"


def test_wrong_password_and_unknown_user_same_error(client):
    wrong = client.post(
        "/api/auth/login",
        json={"username": "teacher_demo", "password": "wrong-password"},
    )
    unknown = client.post(
        "/api/auth/login",
        json={"username": "no_such_user", "password": "wrong-password"},
    )
    assert wrong.status_code == 401 and unknown.status_code == 401
    assert wrong.json()["error"]["code"] == "AUTH_REQUIRED"
    assert unknown.json()["error"]["code"] == "AUTH_REQUIRED"
    assert wrong.json()["error"]["message"] == unknown.json()["error"]["message"]
    assert wrong.json()["error"]["message"] == "用户名或密码错误"


def test_acl11_login_rate_limit(client):
    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"username": "teacher_demo", "password": "wrong-password"},
        )
        assert response.status_code == 401
    blocked = client.post(
        "/api/auth/login",
        json={"username": "teacher_demo", "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    # Same generic behavior for a non-existent account (does not leak existence).
    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"username": "ghost_user", "password": "wrong-password"},
        )
        assert response.status_code == 401
    blocked_ghost = client.post(
        "/api/auth/login",
        json={"username": "ghost_user", "password": "wrong-password"},
    )
    assert blocked_ghost.status_code == 429
    assert blocked_ghost.json()["error"]["code"] == "RATE_LIMITED"


def test_invalid_missing_and_expired_token(client, app, teacher_headers):
    no_token = client.get("/api/auth/me")
    assert no_token.status_code == 401
    assert no_token.json()["error"]["code"] == "AUTH_REQUIRED"

    malformed = client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert malformed.status_code == 401
    assert malformed.json()["error"]["code"] == "AUTH_REQUIRED"

    payload = {
        "sub": "usr_teacher_demo",
        "role": "teacher",
        "org_id": "org_demo",
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
    }
    expired_token = jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")
    expired = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "AUTH_REQUIRED"

    # Disabled account is rejected at login and for an already issued token.
    with app.state.session_factory() as db:
        user = db.scalar(select(User).where(User.username == "teacher_demo"))
        assert user is not None
        user.disabled_at = utc_now_iso()
        db.commit()
    login = client.post(
        "/api/auth/login",
        json={"username": "teacher_demo", "password": "demo-pass-123"},
    )
    assert login.status_code == 401
    me = client.get("/api/auth/me", headers=teacher_headers)
    assert me.status_code == 401
    assert me.json()["error"]["code"] == "AUTH_REQUIRED"


def test_acl01_unauthenticated_activity_list(client):
    response = client.get("/api/activities")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"


def test_classes_teacher_scope_and_admin_scope(client, teacher_headers, admin_headers, second_teacher):
    teacher_classes = client.get("/api/classes", headers=teacher_headers)
    assert teacher_classes.status_code == 200
    assert [c["id"] for c in teacher_classes.json()["classes"]] == ["cls_demo"]
    assert teacher_classes.json()["classes"][0]["age_band"] == "4-5"

    admin_classes = client.get("/api/classes", headers=admin_headers)
    assert admin_classes.status_code == 200
    ids = {c["id"] for c in admin_classes.json()["classes"]}
    assert ids == {"cls_demo", "cls_other"}


def test_acl02_acl03_cross_class_isolation(
    client, teacher_headers, second_teacher
):
    # Teacher B creates an activity in cls_other.
    teacher_b_headers = login_headers(client, "teacher_b", "demo-pass-123")
    generated = client.post(
        "/api/activities/generate",
        headers=teacher_b_headers,
        json={
            "class_id": "cls_other",
            "theme": "影子变变变",
            "materials": ["手电筒", "白色卡纸"],
        },
    )
    assert generated.status_code == 200
    candidate = generated.json()["candidates"][0]
    saved = client.post(
        "/api/activities",
        headers=teacher_b_headers,
        json={
            "class_id": "cls_other",
            "theme": "影子变变变",
            "candidate": candidate,
        },
    )
    assert saved.status_code == 201
    activity_b_id = saved.json()["id"]

    # ACL-02: teacher A cannot read teacher B's activity or class list.
    detail = client.get(f"/api/activities/{activity_b_id}", headers=teacher_headers)
    assert detail.status_code == 403
    assert detail.json()["error"]["code"] == "FORBIDDEN"
    assert "影子" not in detail.text
    filtered_list = client.get(
        "/api/activities", headers=teacher_headers, params={"class_id": "cls_other"}
    )
    assert filtered_list.status_code == 403

    # ACL-03: teacher A cannot generate/save for teacher B's class.
    generate = client.post(
        "/api/activities/generate",
        headers=teacher_headers,
        json={
            "class_id": "cls_other",
            "theme": "影子变变变",
            "materials": ["手电筒", "白色卡纸"],
        },
    )
    assert generate.status_code == 403
    assert generate.json()["error"]["code"] == "FORBIDDEN"

    save = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={
            "class_id": "cls_other",
            "theme": "影子变变变",
            "candidate": candidate,
        },
    )
    assert save.status_code == 403


def test_acl10_admin_readonly_boundary(client, admin_headers, teacher_headers):
    # Admin can read classes/activities but cannot invoke write endpoints.
    assert client.get("/api/classes", headers=admin_headers).status_code == 200
    assert client.get("/api/activities", headers=admin_headers).status_code == 200

    generated = client.post(
        "/api/activities/generate",
        headers=teacher_headers,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
        },
    )
    assert generated.status_code == 200
    candidate = generated.json()["candidates"][0]
    saved = client.post(
        "/api/activities",
        headers=teacher_headers,
        json={"class_id": "cls_demo", "theme": "沉与浮", "candidate": candidate},
    )
    assert saved.status_code == 201
    activity_id = saved.json()["id"]

    for method, url, kwargs in [
        ("post", "/api/activities/generate", {"json": {"class_id": "cls_demo", "theme": "沉与浮", "materials": ["水"]}}),
        ("post", "/api/activities", {"json": {"class_id": "cls_demo", "theme": "沉与浮", "candidate": candidate}}),
        ("patch", f"/api/activities/{activity_id}", {"json": {"title": "管理员修改"}}),
        ("post", f"/api/activities/{activity_id}/approve", {"json": {}}),
        ("post", f"/api/activities/{activity_id}/archive", {}),
    ]:
        response = getattr(client, method)(url, headers=admin_headers, **kwargs)
        assert response.status_code == 403, (method, url, response.text)
        assert response.json()["error"]["code"] == "FORBIDDEN"


def test_only_teacher_and_admin_roles_exist(client, app):
    # Check constraint on role and no parent/child account endpoints.
    response = client.post(
        "/api/auth/login", json={"username": "any_child", "password": "x"}
    )
    assert response.status_code == 401
    from sqlalchemy.exc import IntegrityError
    from app.core.database import new_id

    with app.state.session_factory() as db:
        with pytest.raises(IntegrityError):
            db.add(
                User(
                    id=new_id("usr"),
                    org_id="org_demo",
                    username="child_user",
                    password_hash="x",
                    display_name="child",
                    role="child",
                    created_at=utc_now_iso(),
                )
            )
            db.flush()
        db.rollback()
