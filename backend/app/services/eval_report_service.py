from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_REQUIRED_KEYS = {"layer", "status", "summary", "cases"}


def _load_report(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    if not _REQUIRED_KEYS.issubset(data.keys()):
        return None
    if not isinstance(data.get("summary"), dict) or not isinstance(
        data.get("cases"), list
    ):
        return None
    if not isinstance(data.get("layer"), str) or not isinstance(
        data.get("status"), str
    ):
        return None
    return data


def list_eval_reports(reports_dir: str | Path, *, limit: int = 20) -> list[dict[str, Any]]:
    directory = Path(reports_dir)
    if not directory.is_dir():
        return []
    files = sorted(
        (path for path in directory.glob("*.json") if path.is_file()),
        key=lambda path: path.name,
        reverse=True,
    )
    reports: list[dict[str, Any]] = []
    for path in files:
        if len(reports) >= limit:
            break
        data = _load_report(path)
        if data is None:
            continue
        reports.append(
            {
                "name": path.name,
                "report_version": data.get("report_version"),
                "layer": data["layer"],
                "status": data["status"],
                "started_at": data.get("started_at"),
                "finished_at": data.get("finished_at"),
                "provider": data.get("provider"),
                "model": data.get("model"),
                "engine_version": data.get("engine_version"),
                "content_version": data.get("content_version"),
                "summary": data["summary"],
                "cases": data["cases"],
            }
        )
    return reports
