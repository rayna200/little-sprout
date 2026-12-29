from __future__ import annotations

from typing import Any

ERROR_STATUS_CODES: dict[str, int] = {
    "AUTH_REQUIRED": 401,
    "FORBIDDEN": 403,
    "CLASS_NOT_FOUND": 404,
    "ACTIVITY_NOT_FOUND": 404,
    "TASK_NOT_FOUND": 404,
    "RESOURCE_NOT_FOUND": 404,
    "INVALID_INPUT": 400,
    "THEME_AGE_NOT_SUPPORTED": 400,
    "SCHEMA_VALIDATION_FAILED": 422,
    "SAFETY_BLOCKED": 422,
    "ACTIVITY_NOT_APPROVED": 409,
    "ACTIVITY_IMMUTABLE": 409,
    "WARNINGS_NOT_ACKNOWLEDGED": 409,
    "RESOURCE_IMMUTABLE": 409,
    "RATE_LIMITED": 429,
    "LLM_TIMEOUT": 504,
    "LLM_UNAVAILABLE": 503,
    "INTERNAL_ERROR": 500,
}


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        details: Any | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details if details is not None else {}
        self.status_code = status_code or ERROR_STATUS_CODES.get(code, 400)


def error_envelope(
    *,
    request_id: str,
    code: str,
    message: str,
    details: Any | None = None,
) -> dict[str, Any]:
    return {
        "error": {"code": code, "message": message, "details": details or {}},
        "request_id": request_id,
    }
