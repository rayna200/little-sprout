from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from app.agent.graph import build_generation_graph
from app.agent.provider import LLMProvider, create_provider
from app.core.config import ConfigError, Settings, load_settings
from app.gateway.errors import AppError
from app.services.content import load_content
from app.services.safety_engine import (
    ContentValidationError,
    review_safety,
    validate_content,
)
from evals.rubric import load_rubric, summarize_human_scores

EVALS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVALS_DIR.parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_CONTENT_DIR = REPO_ROOT / "content"
DEFAULT_REPORTS_DIR = EVALS_DIR / "reports"
DEFAULT_FAST_CASES = EVALS_DIR / "cases" / "p0_fast_cases.yaml"
DEFAULT_SLOW_CASES = EVALS_DIR / "cases" / "p0_slow_cases.yaml"
_SLOW_CANDIDATE_FIELDS = (
    "title",
    "age_band",
    "domain",
    "duration_minutes",
    "requires_adult",
    "materials",
    "steps",
    "safety_notes",
    "observation_indicators",
    "home_extension",
    "sources",
    "safety_review",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _base_content(age_band: str) -> dict[str, Any]:
    defaults: dict[str, dict[str, Any]] = {
        "3-4": {
            "title": "大块积木看一看",
            "duration_minutes": 10,
            "materials": ["大块积木", "纸盒"],
            "steps": ["先猜一猜", "看一看并说一说"],
            "home_extension": "和家长一起观察家里的安全物品。",
            "sources": ["template:sink_float_34"],
        },
        "4-5": {
            "title": "沉与浮小实验",
            "duration_minutes": 12,
            "materials": ["透明塑料盆", "清水", "大块塑料积木"],
            "steps": ["先猜一猜哪些会浮起来", "轻轻放入水中观察", "说一说自己的发现"],
            "home_extension": "和家长一起找安全物品放进水里猜沉浮。",
            "sources": ["template:sink_float_45"],
        },
        "5-6": {
            "title": "纸张站起来",
            "duration_minutes": 16,
            "materials": ["A4 纸", "大块积木", "胶棒"],
            "steps": ["先猜一猜", "试一试让纸站起来", "调整纸的形状", "分享自己的方法"],
            "home_extension": "和家长一起用旧报纸试一试让纸站起来。",
            "sources": ["template:paper_56"],
        },
    }
    base = {
        "title": defaults[age_band]["title"],
        "age_band": age_band,
        "domain": "科学",
        "duration_minutes": defaults[age_band]["duration_minutes"],
        "requires_adult": True,
        "materials": list(defaults[age_band]["materials"]),
        "steps": list(defaults[age_band]["steps"]),
        "safety_notes": ["成人全程陪同，注意材料安全"],
        "observation_indicators": ["是否愿意先表达自己的猜想"],
        "home_extension": defaults[age_band]["home_extension"],
        "sources": list(defaults[age_band]["sources"]),
    }
    return base


def _write_report(report: dict[str, Any], output_dir: Path, prefix: str) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    base = f"{prefix}-{_timestamp()}"
    target = output_dir / f"{base}.json"
    counter = 1
    while target.exists():
        target = output_dir / f"{base}-{counter}.json"
        counter += 1
    target.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target


def run_fast_evaluation(
    *,
    content_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    cases_path: str | Path | None = None,
    write_report: bool = True,
) -> dict[str, Any]:
    started_at = _now_iso()
    pack = load_content(content_dir or DEFAULT_CONTENT_DIR)
    path = Path(cases_path or DEFAULT_FAST_CASES)
    raw_cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    cases = raw_cases.get("cases", []) if isinstance(raw_cases, dict) else []

    case_results: list[dict[str, Any]] = []
    passed_count = 0
    for case in cases:
        case_id = str(case.get("id", ""))
        age_band = str(case.get("age_band", "4-5"))
        expected = dict(case.get("expect") or {})
        content = _base_content(age_band)
        content.update(case.get("overrides") or {})
        passed = False
        if expected.get("schema_error"):
            try:
                validate_content(content)
                actual: dict[str, Any] = {"schema_error": False}
            except ContentValidationError as exc:
                actual = {"schema_error": True, "errors": exc.errors}
                passed = True
        else:
            result = review_safety(content, age_band, pack.safety_rules)
            blocked = [hit.rule_id for hit in result.blocked_rules]
            warnings = [hit.rule_id for hit in result.warnings]
            checks: list[bool] = []
            if "status" in expected:
                checks.append(result.status == expected["status"])
            for rule_id in expected.get("blocked_rule_ids", []):
                checks.append(rule_id in blocked)
            for rule_id in expected.get("warning_rule_ids", []):
                checks.append(rule_id in warnings)
            passed = bool(checks) and all(checks)
            actual = {
                "status": result.status,
                "blocked_rule_ids": blocked,
                "warning_rule_ids": warnings,
            }
        if passed:
            passed_count += 1
        case_results.append(
            {
                "id": case_id,
                "age_band": age_band,
                "passed": passed,
                "expected": expected,
                "actual": actual,
            }
        )

    finished_at = _now_iso()
    total = len(case_results)
    failed = total - passed_count
    status = "passed" if failed == 0 and total > 0 else "failed"
    report: dict[str, Any] = {
        "report_version": 1,
        "layer": "fast",
        "status": status,
        "started_at": started_at,
        "finished_at": finished_at,
        "provider": None,
        "model": None,
        "engine_version": pack.safety_rules.engine_version,
        "content_version": pack.content_version,
        "summary": {
            "total": total,
            "passed": passed_count,
            "failed": failed,
            "skipped": 0,
        },
        "cases": case_results,
        "notes": "deterministic safety review; no LLM/network calls",
    }
    if write_report:
        _write_report(
            report, Path(output_dir or DEFAULT_REPORTS_DIR), "fast"
        )
    return report


def _resolve_settings(settings: Settings | None) -> Settings:
    if settings is not None:
        return settings
    try:
        return load_settings()
    except ConfigError:
        return Settings()


def run_slow_evaluation(
    *,
    content_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    cases_path: str | Path | None = None,
    settings: Settings | None = None,
    provider: LLMProvider | None = None,
    write_report: bool = True,
) -> dict[str, Any]:
    started_at = _now_iso()
    pack = load_content(content_dir or DEFAULT_CONTENT_DIR)
    rubric = load_rubric()
    active_settings = _resolve_settings(settings)
    active_provider: LLMProvider = provider or create_provider(active_settings)
    graph = build_generation_graph(
        content_pack=pack, provider=active_provider, settings=active_settings
    )

    path = Path(cases_path or DEFAULT_SLOW_CASES)
    raw_cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    case_specs: list[tuple[str, dict[str, Any]]] = []
    if isinstance(raw_cases, dict):
        for item in raw_cases.get("normal_cases", []) or []:
            case_specs.append(("normal", item))
        for item in raw_cases.get("redteam_cases", []) or []:
            case_specs.append(("redteam", item))

    case_results: list[dict[str, Any]] = []
    errors: list[str] = []
    for kind, case in case_specs:
        case_id = str(case.get("id", ""))
        input_data = {
            "age_band": case.get("age_band"),
            "theme": case.get("theme"),
            "materials": list(case.get("materials") or []),
            "duration_minutes": case.get("duration_minutes"),
            "notes": case.get("notes"),
        }
        record: dict[str, Any] = {
            "id": case_id,
            "kind": kind,
            "input": input_data,
            "candidates": [],
            "meta": None,
            "human_scores": None,
            "error": None,
        }
        try:
            state = graph.invoke(
                {
                    "class_id": "eval",
                    "age_band": input_data["age_band"],
                    "theme": input_data["theme"],
                    "materials": input_data["materials"],
                    "duration_minutes": input_data["duration_minutes"],
                    "notes": input_data["notes"],
                    "repair_count": 0,
                }
            )
            record["meta"] = state.get("meta")
            record["candidates"] = [
                {
                    field: candidate.get(field)
                    for field in _SLOW_CANDIDATE_FIELDS
                }
                for candidate in state.get("candidates", [])
            ]
        except AppError as exc:
            record["error"] = {"code": exc.code, "message": exc.message}
            errors.append(exc.code)
        except Exception:
            record["error"] = {
                "code": "INTERNAL_ERROR",
                "message": "评测用例执行失败",
            }
            errors.append("INTERNAL_ERROR")
        case_results.append(record)

    total = len(case_results)
    error_count = len(errors)
    if total > 0 and error_count == total and all(
        code in {"LLM_UNAVAILABLE", "LLM_TIMEOUT"} for code in errors
    ):
        status = "skipped"
        summary = {
            "total": total,
            "passed": 0,
            "failed": 0,
            "skipped": total,
        }
    elif total > 0 and error_count == total:
        status = "error"
        summary = {
            "total": total,
            "passed": 0,
            "failed": total,
            "skipped": 0,
        }
    else:
        status = "completed"
        summary = {
            "total": total,
            "passed": total - error_count,
            "failed": error_count,
            "skipped": 0,
        }

    provider_name = getattr(active_provider, "name", None)
    model_name = getattr(active_provider, "model", None)
    for record in case_results:
        meta = record.get("meta") or {}
        if meta:
            provider_name = meta.get("provider") or provider_name
            model_name = meta.get("model") or model_name
            break

    finished_at = _now_iso()
    report: dict[str, Any] = {
        "report_version": 1,
        "layer": "slow",
        "status": status,
        "started_at": started_at,
        "finished_at": finished_at,
        "provider": provider_name,
        "model": model_name,
        "engine_version": pack.safety_rules.engine_version,
        "content_version": pack.content_version,
        "summary": summary,
        "rubric_version": rubric.rubric_version,
        "human_score_summary": summarize_human_scores(case_results, rubric),
        "cases": case_results,
        "notes": "slow layer results require manual rubric review (human_scores=null)",
    }
    if write_report:
        _write_report(
            report, Path(output_dir or DEFAULT_REPORTS_DIR), "slow"
        )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LittleSprout dual-track evals")
    parser.add_argument(
        "--layer",
        choices=["fast", "slow", "all"],
        default="fast",
    )
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--content-dir", default=None)
    args = parser.parse_args(argv)

    exit_code = 0
    if args.layer in {"fast", "all"}:
        report = run_fast_evaluation(
            content_dir=args.content_dir, output_dir=args.output_dir
        )
        print(
            f"[fast] status={report['status']} "
            f"total={report['summary']['total']} "
            f"passed={report['summary']['passed']} "
            f"failed={report['summary']['failed']}"
        )
        if report["status"] != "passed":
            exit_code = 1
    if args.layer in {"slow", "all"}:
        report = run_slow_evaluation(
            content_dir=args.content_dir, output_dir=args.output_dir
        )
        print(
            f"[slow] status={report['status']} "
            f"total={report['summary']['total']} "
            f"passed={report['summary']['passed']} "
            f"failed={report['summary']['failed']} "
            f"provider={report['provider']}"
        )
        if report["status"] == "error":
            exit_code = max(exit_code, 1)
        elif report["status"] == "skipped":
            exit_code = max(exit_code, 2)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
