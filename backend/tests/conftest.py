from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.application import create_app  # noqa: E402
from app.core.config import load_settings  # noqa: E402
from app.core.database import new_id, utc_now_iso  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.db import Classroom, User  # noqa: E402
from app.seed import seed_database  # noqa: E402

CONTENT_DIR = REPO_ROOT / "content"
TEST_JWT_SECRET = "test-secret-key-with-at-least-32-bytes!!"


def make_settings(tmp_path: Path, **overrides):
    data = {
        "database_url": f"sqlite:///{tmp_path / f'test_{uuid4().hex}.db'}",
        "jwt_secret": TEST_JWT_SECRET,
        "llm_provider": "mock",
        "content_dir": str(CONTENT_DIR),
        "generation_rate_limit_seconds": 0,
    }
    data.update(overrides)
    return load_settings(**data)


@pytest.fixture
def app_factory(tmp_path: Path):
    def _create(provider=None, **overrides):
        settings = make_settings(tmp_path, **overrides)
        app = create_app(settings, provider=provider)
        seed_database(app.state.session_factory)
        return app

    return _create


@pytest.fixture
def app(app_factory):
    return app_factory()


@pytest.fixture
def client(app):
    return TestClient(app)


def login_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def teacher_headers(client):
    return login_headers(client, "teacher_demo", "demo-pass-123")


@pytest.fixture
def admin_headers(client):
    return login_headers(client, "admin_demo", "demo-admin-pass-123")


@pytest.fixture
def second_teacher(app):
    with app.state.session_factory() as db:
        teacher = User(
            id=new_id("usr"),
            org_id="org_demo",
            username="teacher_b",
            password_hash=hash_password("demo-pass-123"),
            display_name="教师B",
            role="teacher",
            created_at=utc_now_iso(),
        )
        db.add(teacher)
        db.flush()
        classroom = Classroom(
            id="cls_other",
            org_id="org_demo",
            name="小班A",
            age_band="3-4",
            teacher_id=teacher.id,
            created_at=utc_now_iso(),
        )
        db.add(classroom)
        db.commit()
        return {
            "user_id": teacher.id,
            "username": "teacher_b",
            "password": "demo-pass-123",
            "class_id": classroom.id,
        }
