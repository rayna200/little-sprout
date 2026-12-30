from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class ConfigError(RuntimeError):
    """Raised when environment configuration is missing or invalid."""


def _repo_root() -> Path:
    # app/core/config.py -> app/core -> app -> backend -> repo root
    return Path(__file__).resolve().parents[3]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_env: str = "development"
    database_url: str = "sqlite:///./little_sprout.db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 720
    llm_provider: Literal["mock", "deepseek"] = "mock"
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: int = 120
    llm_max_output_tokens: int = 8192
    llm_json_mode: bool = True
    parent_task_ttl_days: int = 7
    generation_rate_limit_seconds: int = 30
    content_dir: str = str(_repo_root() / "content")
    max_request_body_bytes: int = 1024 * 1024
    login_rate_limit_failures: int = 5
    login_rate_limit_window_seconds: int = 900
    parent_rate_limit_requests: int = 60
    parent_rate_limit_window_seconds: int = 60
    evals_reports_dir: str = str(_repo_root() / "backend" / "evals" / "reports")
    frontend_dist_dir: str = str(_repo_root() / "frontend" / "dist")
    admin_resource_rate_limit_requests: int = 60
    admin_resource_rate_limit_window_seconds: int = 60

    @classmethod
    def from_env(cls, **overrides: Any) -> "Settings":
        env_file = Path(__file__).resolve().parents[2] / ".env"
        if env_file.exists():
            try:
                from dotenv import load_dotenv

                load_dotenv(env_file, override=False)
            except Exception:
                pass

        def _str(name: str, default: str) -> str:
            value = os.environ.get(name)
            return default if value is None else value

        def _int(name: str, default: int) -> int:
            value = os.environ.get(name)
            if value is None or value.strip() == "":
                return default
            try:
                return int(value)
            except ValueError as exc:
                raise ConfigError(f"{name} 必须是整数") from exc

        def _bool(name: str, default: bool) -> bool:
            value = os.environ.get(name)
            if value is None or value.strip() == "":
                return default
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off"}:
                return False
            raise ConfigError(f"{name} 必须是布尔值（true/false）")

        provider = _str("LLM_PROVIDER", "mock").strip() or "mock"
        data: dict[str, Any] = {
            "app_env": _str("APP_ENV", "development"),
            "database_url": _str("DATABASE_URL", "sqlite:///./little_sprout.db"),
            "jwt_secret": _str("JWT_SECRET", "change-me"),
            "jwt_expire_minutes": _int("JWT_EXPIRE_MINUTES", 720),
            "llm_provider": provider,
            "llm_base_url": _str("LLM_BASE_URL", "https://api.deepseek.com"),
            "llm_api_key": _str("LLM_API_KEY", ""),
            "llm_model": _str("LLM_MODEL", ""),
            "llm_timeout_seconds": _int("LLM_TIMEOUT_SECONDS", 120),
            "llm_max_output_tokens": _int("LLM_MAX_OUTPUT_TOKENS", 8192),
            "llm_json_mode": _bool("LLM_JSON_MODE", True),
            "parent_task_ttl_days": _int("PARENT_TASK_TTL_DAYS", 7),
            "generation_rate_limit_seconds": _int("GENERATION_RATE_LIMIT_SECONDS", 30),
            "content_dir": _str("CONTENT_DIR", str(_repo_root() / "content")),
            "max_request_body_bytes": _int("MAX_REQUEST_BODY_BYTES", 1024 * 1024),
            "login_rate_limit_failures": _int("LOGIN_RATE_LIMIT_FAILURES", 5),
            "login_rate_limit_window_seconds": _int("LOGIN_RATE_LIMIT_WINDOW_SECONDS", 900),
            "parent_rate_limit_requests": _int("PARENT_RATE_LIMIT_REQUESTS", 60),
            "parent_rate_limit_window_seconds": _int("PARENT_RATE_LIMIT_WINDOW_SECONDS", 60),
            "evals_reports_dir": os.environ.get("EVALS_REPORTS_DIR")
            or str(_repo_root() / "backend" / "evals" / "reports"),
            "frontend_dist_dir": os.environ.get("FRONTEND_DIST_DIR")
            or str(_repo_root() / "frontend" / "dist"),
            "admin_resource_rate_limit_requests": _int("ADMIN_RESOURCE_RATE_LIMIT_REQUESTS", 60),
            "admin_resource_rate_limit_window_seconds": _int(
                "ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS", 60
            ),
        }
        data.update(overrides)
        try:
            settings = cls.model_validate(data)
        except Exception as exc:
            raise ConfigError(f"配置非法: {exc}") from exc
        settings.validate_settings()
        return settings

    def validate_settings(self) -> None:
        if self.jwt_secret is None or self.jwt_secret.strip() in {"", "change-me"}:
            raise ConfigError("JWT_SECRET 不能为空或使用默认值 change-me")
        if self.llm_provider == "deepseek":
            missing = [
                name
                for name, value in (
                    ("LLM_BASE_URL", self.llm_base_url),
                    ("LLM_API_KEY", self.llm_api_key),
                    ("LLM_MODEL", self.llm_model),
                )
                if not value or not str(value).strip()
            ]
            if missing:
                raise ConfigError(
                    "LLM_PROVIDER=deepseek 时缺少必要配置: " + ", ".join(missing)
                )
        if self.jwt_expire_minutes <= 0:
            raise ConfigError("JWT_EXPIRE_MINUTES 必须大于 0")
        if self.llm_timeout_seconds <= 0:
            raise ConfigError("LLM_TIMEOUT_SECONDS 必须大于 0")
        if self.llm_max_output_tokens <= 0:
            raise ConfigError("LLM_MAX_OUTPUT_TOKENS 必须大于 0")
        if self.generation_rate_limit_seconds < 0:
            raise ConfigError("GENERATION_RATE_LIMIT_SECONDS 不能为负数")
        if self.max_request_body_bytes <= 0:
            raise ConfigError("MAX_REQUEST_BODY_BYTES 必须大于 0")
        if self.login_rate_limit_failures <= 0:
            raise ConfigError("LOGIN_RATE_LIMIT_FAILURES 必须大于 0")
        if self.login_rate_limit_window_seconds <= 0:
            raise ConfigError("LOGIN_RATE_LIMIT_WINDOW_SECONDS 必须大于 0")
        if self.parent_task_ttl_days <= 0:
            raise ConfigError("PARENT_TASK_TTL_DAYS 必须大于 0")
        if self.parent_rate_limit_requests <= 0:
            raise ConfigError("PARENT_RATE_LIMIT_REQUESTS 必须大于 0")
        if self.parent_rate_limit_window_seconds <= 0:
            raise ConfigError("PARENT_RATE_LIMIT_WINDOW_SECONDS 必须大于 0")
        if not self.evals_reports_dir or not str(self.evals_reports_dir).strip():
            raise ConfigError("EVALS_REPORTS_DIR 不能为空")
        if not self.frontend_dist_dir or not str(self.frontend_dist_dir).strip():
            raise ConfigError("FRONTEND_DIST_DIR 不能为空")
        if self.admin_resource_rate_limit_requests <= 0:
            raise ConfigError("ADMIN_RESOURCE_RATE_LIMIT_REQUESTS 必须大于 0")
        if self.admin_resource_rate_limit_window_seconds <= 0:
            raise ConfigError("ADMIN_RESOURCE_RATE_LIMIT_WINDOW_SECONDS 必须大于 0")


def load_settings(**overrides: Any) -> Settings:
    return Settings.from_env(**overrides)
