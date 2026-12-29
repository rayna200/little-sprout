from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gateway.deps import get_current_user, get_db
from app.gateway.errors import AppError
from app.core.security import create_access_token, verify_password
from app.models.db import User
from app.schemas.auth import LoginRequest, LoginResponse, UserOut
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,  # type: ignore[arg-type]
        org_id=user.org_id,
    )


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> LoginResponse:
    settings = request.app.state.settings
    limiter = request.app.state.login_limiter
    username = payload.username.strip()
    key = username.lower()
    if limiter.is_locked(key):
        raise AppError("RATE_LIMITED", "登录尝试过于频繁，请稍后再试", status_code=429)

    user = db.scalar(select(User).where(User.username == username))
    if (
        user is None
        or user.disabled_at is not None
        or not verify_password(payload.password, user.password_hash)
    ):
        limiter.record_failure(key)
        raise AppError("AUTH_REQUIRED", "用户名或密码错误", status_code=401)

    limiter.reset(key)
    record_audit(
        db,
        org_id=user.org_id,
        actor_id=user.id,
        action="auth.login",
        resource_type="auth",
        resource_id=user.id,
        metadata={},
    )
    db.commit()
    token = create_access_token(
        user_id=user.id, role=user.role, org_id=user.org_id, settings=settings
    )
    return LoginResponse(access_token=token, user=_user_out(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)
