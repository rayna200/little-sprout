from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.gateway.errors import AppError, error_envelope


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        request.state.error_code = exc.code
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(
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
            content=error_envelope(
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
            content=error_envelope(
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
            content=error_envelope(
                request_id=getattr(request.state, "request_id", ""),
                code="INTERNAL_ERROR",
                message="服务暂时不可用",
            ),
        )
