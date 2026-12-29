from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import Settings
from app.gateway.errors import AppError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(
    *,
    user_id: str,
    role: str,
    org_id: str,
    settings: Settings,
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "org_id": org_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as exc:
        raise AppError("AUTH_REQUIRED", "登录已过期，请重新登录", status_code=401) from exc
    except jwt.PyJWTError as exc:
        raise AppError("AUTH_REQUIRED", "无效的登录凭证", status_code=401) from exc
    if not isinstance(payload, dict) or not payload.get("sub"):
        raise AppError("AUTH_REQUIRED", "无效的登录凭证", status_code=401)
    return payload


def generate_parent_token() -> str:
    """Generate a URL-safe 32-byte random token for anonymous parent tasks."""
    return secrets.token_urlsafe(32)


def hash_parent_token(token: str) -> str:
    """Return the SHA-256 hex digest stored in parent_tasks.token_hash."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
