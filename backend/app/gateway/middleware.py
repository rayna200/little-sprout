from __future__ import annotations

import time
from typing import Any, Callable
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.gateway.errors import error_envelope
from app.gateway.logging import log_request


def register_request_middleware(app: FastAPI, settings: Settings) -> None:
    @app.middleware("http")
    async def request_context_middleware(
        request: Request, call_next: Callable[..., Any]
    ) -> Any:
        request_id = request.headers.get("X-Request-Id") or uuid4().hex
        request.state.request_id = request_id
        request.state.user_id = None
        request.state.role = None
        request.state.error_code = None
        started = time.perf_counter()

        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            if int(content_length) > settings.max_request_body_bytes:
                request.state.error_code = "INVALID_INPUT"
                response = JSONResponse(
                    status_code=413,
                    content=error_envelope(
                        request_id=request_id,
                        code="INVALID_INPUT",
                        message="请求体过大",
                    ),
                )
                response.headers["X-Request-Id"] = request_id
                latency_ms = int((time.perf_counter() - started) * 1000)
                log_request(
                    request_id=request_id,
                    method=request.method,
                    path=request.url.path,
                    user_id=None,
                    role=None,
                    status=413,
                    latency_ms=latency_ms,
                    error_code="INVALID_INPUT",
                )
                return response

        try:
            response = await call_next(request)
        except Exception:
            request.state.error_code = "INTERNAL_ERROR"
            response = JSONResponse(
                status_code=500,
                content=error_envelope(
                    request_id=request_id,
                    code="INTERNAL_ERROR",
                    message="服务暂时不可用",
                ),
            )

        response.headers["X-Request-Id"] = request_id
        latency_ms = int((time.perf_counter() - started) * 1000)
        log_request(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            user_id=getattr(request.state, "user_id", None),
            role=getattr(request.state, "role", None),
            status=response.status_code,
            latency_ms=latency_ms,
            error_code=getattr(request.state, "error_code", None),
        )
        return response
