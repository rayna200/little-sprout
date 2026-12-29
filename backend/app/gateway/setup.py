from __future__ import annotations

from fastapi import FastAPI

from app.core.config import Settings
from app.gateway.handlers import register_exception_handlers
from app.gateway.logging import setup_logging
from app.gateway.middleware import register_request_middleware
from app.gateway.rate_limit import (
    AdminWriteRateLimiter,
    GenerationRateLimiter,
    LoginRateLimiter,
    ParentRateLimiter,
)


def setup_gateway(app: FastAPI, settings: Settings) -> None:
    setup_logging()
    app.state.login_limiter = LoginRateLimiter(
        max_failures=settings.login_rate_limit_failures,
        window_seconds=settings.login_rate_limit_window_seconds,
    )
    app.state.generation_limiter = GenerationRateLimiter(
        window_seconds=settings.generation_rate_limit_seconds
    )
    app.state.parent_rate_limiter = ParentRateLimiter(
        requests=settings.parent_rate_limit_requests,
        window_seconds=settings.parent_rate_limit_window_seconds,
    )
    app.state.admin_resource_rate_limiter = AdminWriteRateLimiter(
        requests=settings.admin_resource_rate_limit_requests,
        window_seconds=settings.admin_resource_rate_limit_window_seconds,
    )
    register_request_middleware(app, settings)
    register_exception_handlers(app)
