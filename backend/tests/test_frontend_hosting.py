from __future__ import annotations

import pytest

from app.application import create_app
from app.core.config import ConfigError, load_settings
from tests.conftest import CONTENT_DIR, TEST_JWT_SECRET, make_settings


def _make_dist(root):
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><body><div id=\"root\">SPA INDEX</div></body></html>",
        encoding="utf-8",
    )
    (dist / "assets" / "app.js").write_text("console.log('ok');", encoding="utf-8")
    return dist


def test_frontend_dist_config(tmp_path):
    base = {
        "jwt_secret": TEST_JWT_SECRET,
        "database_url": f"sqlite:///{tmp_path / 'fe.db'}",
        "content_dir": str(CONTENT_DIR),
    }
    settings = load_settings(**base)
    assert settings.frontend_dist_dir.replace("\\", "/").endswith("frontend/dist")
    overridden = load_settings(**base, frontend_dist_dir=str(tmp_path / "dist"))
    assert overridden.frontend_dist_dir == str(tmp_path / "dist")
    with pytest.raises(ConfigError):
        load_settings(**base, frontend_dist_dir="   ")


def test_static_hosting_spa_fallback_and_assets(tmp_path):
    from fastapi.testclient import TestClient

    dist = _make_dist(tmp_path)
    app = create_app(make_settings(tmp_path, frontend_dist_dir=str(dist)))
    client = TestClient(app)

    for path in [
        "/",
        "/login",
        "/teacher/activities",
        "/p/some-token",
        "/admin",
        "/admin/resources",
    ]:
        response = client.get(path)
        assert response.status_code == 200, path
        assert "SPA INDEX" in response.text
        assert "text/html" in response.headers.get("content-type", "")

    asset = client.get("/assets/app.js")
    assert asset.status_code == 200
    assert "javascript" in asset.headers.get("content-type", "")
    assert "console.log" in asset.text

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert "SPA INDEX" not in health.text

    unknown_api = client.get("/api/does-not-exist")
    assert unknown_api.status_code == 404
    body = unknown_api.json()
    assert body["error"]["code"] == "INVALID_INPUT"
    assert body["request_id"]
    assert "SPA INDEX" not in unknown_api.text


def test_static_hosting_blocks_path_traversal(tmp_path):
    from fastapi.testclient import TestClient

    dist = _make_dist(tmp_path)
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP SECRET", encoding="utf-8")
    app = create_app(make_settings(tmp_path, frontend_dist_dir=str(dist)))
    client = TestClient(app)
    for path in [
        "/../secret.txt",
        "/%2e%2e/secret.txt",
        "/assets/../../secret.txt",
        "/assets/%2e%2e/%2e%2e/secret.txt",
    ]:
        response = client.get(path)
        assert response.status_code in {200, 404}, path
        assert "TOP SECRET" not in response.text


def test_without_dist_api_works_and_spa_not_served(tmp_path):
    from fastapi.testclient import TestClient

    app = create_app(
        make_settings(tmp_path, frontend_dist_dir=str(tmp_path / "missing"))
    )
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    response = client.get("/teacher/activities")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"]
    assert body["request_id"]
