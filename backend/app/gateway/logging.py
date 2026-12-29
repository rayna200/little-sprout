from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

logger = logging.getLogger("littlesprout")

_PARENT_TOKEN_PATH_RE = re.compile(r"^(/api/parent/tasks/)([^/]+)(/.*)?$")


def redact_log_path(path: str) -> str:
    match = _PARENT_TOKEN_PATH_RE.match(path)
    if not match:
        return path
    suffix = match.group(3) or ""
    return f"{match.group(1)}[redacted]{suffix}"


def setup_logging() -> None:
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.setLevel(logging.INFO)
    # Our structured request logger is the single access log; disable uvicorn's
    # default access log so tokens in /api/parent/tasks/<token> are never printed.
    logging.getLogger("uvicorn.access").disabled = True


def log_request(
    *,
    request_id: str,
    method: str,
    path: str,
    user_id: str | None,
    role: str | None,
    status: int,
    latency_ms: int,
    error_code: str | None,
) -> None:
    entry: dict[str, Any] = {
        "ts": int(time.time()),
        "request_id": request_id,
        "level": "info",
        "method": method,
        "path": redact_log_path(path),
        "user_id": user_id,
        "role": role,
        "status": status,
        "latency_ms": latency_ms,
        "error_code": error_code,
    }
    logger.info(json.dumps(entry, ensure_ascii=False))
