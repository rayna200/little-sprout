from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.agent.graph import build_generation_graph
from app.agent.provider import LLMProvider, create_provider
from app.api import activities, admin, auth, classes, health, parent, parent_tasks
from app.core.config import Settings, load_settings
from app.core.database import init_db, make_engine, make_session_factory
from app.core.errors import AppError
from app.services.content import load_content
from app.services.rate_limit import (
    GenerationRateLimiter,
    LoginRateLimiter,
    ParentRateLimiter,
)

logger = logging.getLogger("littlesprout")

_SECRET_FIELD_TOKENS = ("password", "token", "secret", "api_key", "authorization")
_PARENT_TOKEN_PATH_RE = re.compile(r"^(/api/parent/tasks/)([^/]+)(/.*)?$")


def _redact_log_path(path: str) -> str:
    match = _PARENT_TOKEN_PATH_RE.match(path)
    if not match:
        return path
    suffix = match.group(3) or ""
    return f"{match.group(1)}[redacted]{suffix}"


def _setup_logging() -> None:
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.setLevel(logging.INFO)
    # Our structured request logger is the single access log; disable uvicorn's
    # default access log so tokens in /api/parent/tasks/<token> are never printed.
    logging.getLogger("uvicorn.access").disabled = True


def _error_envelope(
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


def create_app(
    settings: Settings | None = None,
    provider: LLMProvider | None = None,
) -> FastAPI:
    _setup_logging()
    settings = settings or load_settings()
    engine = make_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    content_pack = load_content(settings.content_dir)
    active_provider = provider or create_provider(settings)
    generation_graph = build_generation_graph(
        content_pack=content_pack, provider=active_provider, settings=settings
    )

    app = FastAPI(title="LittleSprout API", version="0.1.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.content_pack = content_pack
    app.state.provider = active_provider
    app.state.generation_graph = generation_graph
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
                    content=_error_envelope(
                        request_id=request_id,
                        code="INVALID_INPUT",
                        message="请求体过大",
                    ),
                )
                response.headers["X-Request-Id"] = request_id
                latency_ms = int((time.perf_counter() - started) * 1000)
                logger.info(
                    json.dumps(
                        {
                            "ts": int(time.time()),
                            "request_id": request_id,
                            "level": "info",
                            "method": request.method,
                            "path": _redact_log_path(request.url.path),
                            "user_id": None,
                            "role": None,
                            "status": 413,
                            "latency_ms": latency_ms,
                            "error_code": "INVALID_INPUT",
                        },
                        ensure_ascii=False,
                    )
                )
                return response

        try:
            response = await call_next(request)
        except Exception:
            request.state.error_code = "INTERNAL_ERROR"
            response = JSONResponse(
                status_code=500,
                content=_error_envelope(
                    request_id=request_id,
                    code="INTERNAL_ERROR",
                    message="服务暂时不可用",
                ),
            )

        response.headers["X-Request-Id"] = request_id
        latency_ms = int((time.perf_counter() - started) * 1000)
        log_entry = {
            "ts": int(time.time()),
            "request_id": request_id,
            "level": "info",
            "method": request.method,
            "path": _redact_log_path(request.url.path),
            "user_id": getattr(request.state, "user_id", None),
            "role": getattr(request.state, "role", None),
            "status": response.status_code,
            "latency_ms": latency_ms,
            "error_code": getattr(request.state, "error_code", None),
        }
        logger.info(json.dumps(log_entry, ensure_ascii=False))
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        request.state.error_code = exc.code
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_envelope(
                request_id=getattr(request.state, "request_id", ""),
                code=exc.code,
                message=exc.message,
                details=exc.details,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request.state.error_code = "INVALID_INPUT"
        errors = [
            {
                "field": ".".join(str(part) for part in item.get("loc", ())),
                "message": str(item.get("msg", "参数校验失败")),
            }
            for item in exc.errors()
        ]
        return JSONResponse(
            status_code=400,
            content=_error_envelope(
                request_id=getattr(request.state, "request_id", ""),
                code="INVALID_INPUT",
                message="请求参数校验失败",
                details={"errors": errors},
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = {
            401: "AUTH_REQUIRED",
            403: "FORBIDDEN",
            404: "INVALID_INPUT",
            405: "INVALID_INPUT",
        }.get(exc.status_code, "INVALID_INPUT")
        request.state.error_code = code
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_envelope(
                request_id=getattr(request.state, "request_id", ""),
                code=code,
                message=str(exc.detail),
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        request.state.error_code = "INTERNAL_ERROR"
        return JSONResponse(
            status_code=500,
            content=_error_envelope(
                request_id=getattr(request.state, "request_id", ""),
                code="INTERNAL_ERROR",
                message="服务暂时不可用",
            ),
        )

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(classes.router, prefix="/api")
    app.include_router(activities.router, prefix="/api")
    app.include_router(parent_tasks.router, prefix="/api")
    app.include_router(parent.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")

    dist_dir = Path(settings.frontend_dist_dir)
    index_file = dist_dir / "index.html"
    if index_file.is_file():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="frontend-assets",
            )
        dist_resolved = dist_dir.resolve()

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str, request: Request) -> Any:
            if full_path == "api" or full_path.startswith("api/"):
                request.state.error_code = "INVALID_INPUT"
                return JSONResponse(
                    status_code=404,
                    content=_error_envelope(
                        request_id=getattr(request.state, "request_id", ""),
                        code="INVALID_INPUT",
                        message="接口不存在",
                    ),
                )
            if full_path:
                candidate = (dist_dir / full_path).resolve()
                try:
                    candidate.relative_to(dist_resolved)
                except ValueError:
                    return FileResponse(index_file)
                if candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(index_file)

    return app
