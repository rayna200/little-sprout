from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import decode_access_token
from app.gateway.errors import AppError
from app.models.db import User
from app.services.content import ContentPack

_bearer = HTTPBearer(auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_content_pack(request: Request) -> ContentPack:
    return request.app.state.content_pack


def get_db(request: Request) -> Iterator[Session]:
    db: Session = request.app.state.session_factory()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("AUTH_REQUIRED", "请先登录", status_code=401)
    payload = decode_access_token(credentials.credentials, settings)
    user = db.get(User, str(payload.get("sub")))
    if user is None or user.disabled_at is not None:
        raise AppError("AUTH_REQUIRED", "请先登录", status_code=401)
    request.state.user_id = user.id
    request.state.role = user.role
    return user


def require_teacher(user: User = Depends(get_current_user)) -> User:
    if user.role != "teacher":
        raise AppError("FORBIDDEN", "仅教师可执行该操作", status_code=403)
    return user


def require_teacher_or_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in {"teacher", "admin"}:
        raise AppError("FORBIDDEN", "无权访问该资源", status_code=403)
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise AppError("FORBIDDEN", "仅管理员可访问该资源", status_code=403)
    return user


def admin_write_rate_limit(
    request: Request,
    user: User = Depends(require_admin),
) -> User:
    limiter = request.app.state.admin_resource_rate_limiter
    if not limiter.allow(user.id):
        raise AppError("RATE_LIMITED", "操作过于频繁，请稍后再试", status_code=429)
    return user
