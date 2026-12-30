from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_dockerfile_and_dockerignore_config():
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    required_snippets = [
        "FROM node:24-alpine AS frontend-builder",
        "FROM python:3.13-slim AS runtime",
        "npm ci",
        "npm run build",
        "COPY backend/requirements.txt",
        "COPY backend /app/backend",
        "COPY content /app/content",
        "COPY --from=frontend-builder /build/frontend/dist /app/frontend/dist",
        "USER 65534:65534",
        "EXPOSE 8000",
        "HEALTHCHECK",
        "/api/health",
        "CONTENT_DIR=/app/content",
        "FRONTEND_DIST_DIR=/app/frontend/dist",
        "DATABASE_URL=sqlite:////data/little_sprout.db",
        "python -m app.seed",
        "uvicorn app.main:app",
    ]
    for snippet in required_snippets:
        assert snippet in dockerfile, snippet
    assert "sk-" not in dockerfile
    assert "JWT_SECRET=change-me" not in dockerfile

    dockerignore = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8")
    ignored = {line.strip() for line in dockerignore.splitlines() if line.strip()}
    for required in (
        ".git",
        ".env",
        "**/.env",
        "backend/.venv",
        "frontend/node_modules",
        "frontend/dist",
        "backend/*.db",
        "**/__pycache__",
        "openspec",
        "docs",
    ):
        assert required in ignored, required


def test_docker_compose_config():
    compose = yaml.safe_load(
        (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    )
    assert isinstance(compose, dict)
    services = compose["services"]
    assert list(services.keys()) == ["littlesprout"]
    service = services["littlesprout"]
    assert service["build"]["context"] == "."
    assert service["build"]["dockerfile"] == "Dockerfile"
    assert "8000:8000" in service["ports"]
    assert "littlesprout-data:/data" in service["volumes"]
    env = service["environment"]
    assert env["DATABASE_URL"] == "sqlite:////data/little_sprout.db"
    assert "${JWT_SECRET:?" in env["JWT_SECRET"]
    assert env["LLM_PROVIDER"] == "${LLM_PROVIDER:-mock}"
    assert env["LLM_JSON_MODE"] == "true"
    assert env["LLM_MAX_OUTPUT_TOKENS"] == "8192"
    assert env["CONTENT_DIR"] == "/app/content"
    assert env["FRONTEND_DIST_DIR"] == "/app/frontend/dist"
    assert env["EVALS_REPORTS_DIR"] == "/app/backend/evals/reports"
    assert env["PARENT_TASK_TTL_DAYS"] == "7"
    assert "littlesprout-data" in compose["volumes"]
    raw = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "sk-" not in raw
