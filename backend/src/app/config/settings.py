from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Export Buyer Agent"
    environment: Literal["dev", "test", "prod"] = "dev"

    database_url: str = Field(alias="DATABASE_URL")
    admin_database_url: str = Field(alias="ADMIN_DATABASE_URL")
    secret_key: str = Field(alias="SECRET_KEY", min_length=32)
    auth_bridge_secret: str = Field(alias="AUTH_BRIDGE_SECRET", min_length=32)

    cookie_secure: bool = Field(default=True, alias="COOKIE_SECURE")
    session_minutes: int = Field(default=60, alias="SESSION_MINUTES", ge=5, le=1440)
    allowed_origin: str = Field(default="http://localhost:3000", alias="ALLOWED_ORIGIN")

    login_rate_limit: int = Field(default=5, alias="LOGIN_RATE_LIMIT", ge=1)
    login_rate_window_seconds: int = Field(
        default=60, alias="LOGIN_RATE_WINDOW_SECONDS", ge=1
    )

    llm_provider: str = Field(default="stub", alias="LLM_PROVIDER")
    llm_model: str = Field(default="stub-1", alias="LLM_MODEL")
    llm_base_url: str = Field(default="https://api.deepseek.com", alias="LLM_BASE_URL")
    llm_api_key: SecretStr | None = Field(default=None, alias="LLM_API_KEY")
    llm_timeout_seconds: int = Field(
        default=45, alias="LLM_TIMEOUT_SECONDS", ge=5, le=120
    )
    llm_cost_per_1k_usd: float = Field(
        default=0.0, alias="LLM_COST_PER_1K_USD", ge=0
    )
    backend_internal_url: str = Field(
        default="http://localhost:8000", alias="BACKEND_INTERNAL_URL"
    )
    captcha_provider: str = Field(default="dev", alias="CAPTCHA_PROVIDER")
    turnstile_secret: str | None = Field(default=None, alias="TURNSTILE_SECRET")
    demo_ip_daily_limit: int = Field(default=3, alias="DEMO_IP_DAILY_LIMIT", ge=1)
    demo_domain_daily_limit: int = Field(default=1, alias="DEMO_DOMAIN_DAILY_LIMIT", ge=1)
    demo_cache_days: int = Field(default=7, alias="DEMO_CACHE_DAYS", ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
