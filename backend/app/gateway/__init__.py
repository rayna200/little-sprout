"""Explicit gateway layer for LittleSprout.

Owns request middleware, unified errors/exception handlers, authentication
dependencies, and rate limiters. Business layers (api/services/models/agent)
depend inward on this package; this package must not import application/api.
"""

from app.gateway.errors import ERROR_STATUS_CODES, AppError, error_envelope
from app.gateway.logging import log_request, redact_log_path, setup_logging
from app.gateway.rate_limit import (
    AdminWriteRateLimiter,
    GenerationRateLimiter,
    LoginRateLimiter,
    ParentRateLimiter,
)
from app.gateway.setup import setup_gateway

__all__ = [
    "AdminWriteRateLimiter",
    "AppError",
    "ERROR_STATUS_CODES",
    "GenerationRateLimiter",
    "LoginRateLimiter",
    "ParentRateLimiter",
    "error_envelope",
    "log_request",
    "redact_log_path",
    "setup_gateway",
    "setup_logging",
]
