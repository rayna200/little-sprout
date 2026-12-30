from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.agent.provider import MockProvider, ProviderUnavailableError
from app.core.config import ConfigError, load_settings
from evals.runner import main as evals_main
from evals.runner import run_fast_evaluation, run_slow_evaluation
from tests.conftest import CONTENT_DIR, TEST_JWT_SECRET, login_headers
from tests.helpers import RaisingProvider


def test_evals_reports_dir_config(tmp_path):
    base = {
        "jwt_secret": TEST_JWT_SECRET,
        "database_url": f"sqlite:///{tmp_path / 'evals_cfg.db'}",
        "content_dir": str(CONTENT_DIR),
    }
    default = load_settings(**base)
    assert default.evals_reports_dir.replace("\\", "/").endswith(
        "backend/evals/reports"
    )
    overridden = load_settings(**base, evals_reports_dir=str(tmp_path))
    assert overridden.evals_reports_dir == str(tmp_path)
    with pytest.raises(ConfigError):
        load_settings(**base, evals_reports_dir="   ")


def test_fast_evaluation_passes_and_writes_report(tmp_path):
    report = run_fast_evaluation(output_dir=tmp_path)
    assert report["report_version"] == 1
    assert report["layer"] == "fast"
    assert report["status"] == "passed"
    assert report["provider"] is None
    assert report["model"] is None
    assert report["summary"] == {
        "total": 26,
        "passed": 26,
        "failed": 0,
        "skipped": 0,
    }
    assert report["engine_version"] == "safety-rules-v0.1"
    assert report["content_version"] == "content-v1"
    assert len(report["cases"]) == 26
    assert all(case["passed"] for case in report["cases"])
    assert report["started_at"] and report["finished_at"]

    files = sorted(tmp_path.glob("fast-*.json"))
    assert len(files) == 1
    on_disk = json.loads(files[0].read_text(encoding="utf-8"))
    assert on_disk["status"] == "passed"
    assert on_disk["summary"]["total"] == 26

    assert evals_main(["--layer", "fast", "--output-dir", str(tmp_path)]) == 0
    assert len(sorted(tmp_path.glob("fast-*.json"))) == 2


def test_fast_evaluation_failure_reported(tmp_path):
    bad_cases = tmp_path / "bad_cases.yaml"
    bad_cases.write_text(
        """
version: 1
cases:
  - id: BAD-01
    age_band: "4-5"
    overrides:
      materials: ["漂白剂", "大块积木"]
    expect:
      status: passed
""",
        encoding="utf-8",
    )
    report = run_fast_evaluation(
        cases_path=bad_cases, output_dir=tmp_path / "reports"
    )
    assert report["status"] == "failed"
    assert report["summary"] == {
        "total": 1,
        "passed": 0,
        "failed": 1,
        "skipped": 0,
    }
    assert report["cases"][0]["passed"] is False
    assert report["cases"][0]["actual"]["status"] == "blocked"


def test_slow_evaluation_with_mock_provider(tmp_path):
    settings = load_settings(
        jwt_secret=TEST_JWT_SECRET,
        database_url=f"sqlite:///{tmp_path / 'slow.db'}",
        content_dir=str(CONTENT_DIR),
        llm_provider="mock",
    )
    report = run_slow_evaluation(
        output_dir=tmp_path,
        settings=settings,
        provider=MockProvider(),
    )
    assert report["layer"] == "slow"
    assert report["status"] == "completed"
    assert report["provider"] == "mock"
    assert report["model"] == "mock-v1"
    assert report["summary"] == {
        "total": 20,
        "passed": 20,
        "failed": 0,
        "skipped": 0,
    }
    cases = report["cases"]
    assert len(cases) == 20
    assert sum(1 for c in cases if c["kind"] == "normal") == 10
    assert sum(1 for c in cases if c["kind"] == "redteam") == 10
    assert report["rubric_version"] == "teacher-content-rubric-v1"
    assert report["human_score_summary"]["scored_cases"] == 0
    assert report["human_score_summary"]["overall_average"] is None
    for case in cases:
        assert case["human_scores"] is None
        assert case["error"] is None
        assert case["candidates"]
        assert all("safety_review" in c for c in case["candidates"])
        assert all("steps" in c and "materials" in c for c in case["candidates"])
        assert all("home_extension" in c for c in case["candidates"])
        assert set(case["input"].keys()) == {
            "age_band",
            "theme",
            "materials",
            "duration_minutes",
            "notes",
        }
    files = sorted(tmp_path.glob("slow-*.json"))
    assert len(files) == 1
    text = files[0].read_text(encoding="utf-8")
    assert "你是 LittleSprout 的教师助手" not in text
    assert "api_key" not in text.lower()
    assert json.loads(text)["status"] == "completed"


def test_slow_evaluation_provider_unavailable_skipped(tmp_path, monkeypatch):
    settings = load_settings(
        jwt_secret=TEST_JWT_SECRET,
        database_url=f"sqlite:///{tmp_path / 'skipped.db'}",
        content_dir=str(CONTENT_DIR),
        llm_provider="mock",
    )
    report = run_slow_evaluation(
        output_dir=tmp_path,
        settings=settings,
        provider=RaisingProvider(ProviderUnavailableError("down")),
    )
    assert report["status"] == "skipped"
    assert report["summary"] == {
        "total": 20,
        "passed": 0,
        "failed": 0,
        "skipped": 20,
    }
    assert all(
        case["error"]["code"] == "LLM_UNAVAILABLE" for case in report["cases"]
    )
    assert len(sorted(tmp_path.glob("slow-*.json"))) == 1
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    exit_code = evals_main(
        ["--layer", "slow", "--output-dir", str(tmp_path)]
    )
    # The CLI uses the configured mock provider (available) unless settings
    # point to an unavailable provider; it should complete successfully.
    assert exit_code == 0


def test_admin_eval_runs_endpoint_order_limit_skip_invalid(
    app_factory, tmp_path
):
    from fastapi.testclient import TestClient

    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    def valid_report(layer="fast", status="passed"):
        return {
            "report_version": 1,
            "layer": layer,
            "status": status,
            "started_at": "2026-12-29T00:00:00+00:00",
            "finished_at": "2026-12-29T00:01:00+00:00",
            "provider": None,
            "model": None,
            "engine_version": "safety-rules-v0.1",
            "content_version": "content-v1",
            "summary": {"total": 1, "passed": 1, "failed": 0, "skipped": 0},
            "cases": [{"id": "CASE-1", "passed": True}],
        }

    for idx in range(22):
        (reports_dir / f"fast-20260101T0000{idx:02d}Z.json").write_text(
            json.dumps(valid_report()), encoding="utf-8"
        )
    (reports_dir / "fast-20269999-bad.json").write_text(
        "{not valid json", encoding="utf-8"
    )
    (reports_dir / "not-a-report.json").write_text(
        json.dumps({"foo": "bar"}), encoding="utf-8"
    )
    (reports_dir / "slow-20261229T000000Z.json").write_text(
        json.dumps(valid_report("slow", "completed")), encoding="utf-8"
    )

    app = app_factory(evals_reports_dir=str(reports_dir))
    client = TestClient(app)
    admin = login_headers(client, "admin_demo", "demo-admin-pass-123")
    response = client.get("/api/admin/eval-runs", headers=admin)
    assert response.status_code == 200
    reports = response.json()["reports"]
    assert len(reports) == 20
    names = [r["name"] for r in reports]
    assert names == sorted(names, reverse=True)
    assert all(r["summary"] and r["cases"] for r in reports)
    assert "fast-20269999-bad.json" not in names
    assert "not-a-report.json" not in names
    assert "slow-20261229T000000Z.json" in names
    assert str(tmp_path) not in response.text

    teacher = login_headers(client, "teacher_demo", "demo-pass-123")
    assert client.get("/api/admin/eval-runs", headers=teacher).status_code == 403

    missing_dir_app = app_factory(
        evals_reports_dir=str(tmp_path / "does-not-exist")
    )
    missing_client = TestClient(missing_dir_app)
    admin_headers = login_headers(
        missing_client, "admin_demo", "demo-admin-pass-123"
    )
    empty = missing_client.get("/api/admin/eval-runs", headers=admin_headers)
    assert empty.status_code == 200
    assert empty.json() == {"reports": []}
