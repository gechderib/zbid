"""Typed environment configuration.

This is the one place env vars are read. Business configuration that admins can change at
runtime lives in modules/settings (DB-backed) instead — see docs/architecture.md §4.
"""

from __future__ import annotations

import ipaddress
import re
from decimal import Decimal
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_PATTERNS = (
    "changeme",
    "secret",
    "insecure",
    "test-key",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ---- Application ----
    app_env: str = Field("development", alias="APP_ENV")
    app_debug: bool = Field(True, alias="APP_DEBUG")
    app_name: str = Field("zbid", alias="APP_NAME")
    app_url: str = Field("http://localhost:8080", alias="APP_URL")
    api_base_url: str = Field("http://localhost:8080/api/v1", alias="API_BASE_URL")
    secret_key: str = Field(..., alias="SECRET_KEY")

    # ---- Database ----
    database_url: str = Field(..., alias="DATABASE_URL")
    database_url_sync: str = Field(..., alias="DATABASE_URL_SYNC")
    database_pool_size: int = Field(10, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(20, alias="DATABASE_MAX_OVERFLOW")

    # ---- Redis ----
    redis_url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")

    # ---- Security ----
    cors_origins: str = Field("", alias="CORS_ORIGINS")
    trusted_proxy_cidrs: str = Field("", alias="TRUSTED_PROXY_CIDRS")
    admin_access_restriction_enabled: bool = Field(True, alias="ADMIN_ACCESS_RESTRICTION_ENABLED")
    admin_allowed_cidrs: str = Field("", alias="ADMIN_ALLOWED_CIDRS")
    # A shared secret every `/admin/*` request must carry (header `X-Admin-Api-Key`), on top
    # of the normal JWT + permission + MFA checks — see app/middleware/admin_api_key.py for
    # why this is one more layer, not a replacement for any of those.
    admin_api_key: str = Field("", alias="ADMIN_API_KEY")
    access_token_expire_minutes: int = Field(15, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(30, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    rate_limit_login_per_minute: int = Field(5, alias="RATE_LIMIT_LOGIN_PER_MINUTE")
    rate_limit_default_per_minute: int = Field(120, alias="RATE_LIMIT_DEFAULT_PER_MINUTE")
    mfa_issuer_name: str = Field("zbid", alias="MFA_ISSUER_NAME")

    # ---- Chapa ----
    chapa_api_base_url: str = Field("https://api.chapa.global", alias="CHAPA_API_BASE_URL")
    chapa_private_key: str = Field("", alias="CHAPA_PRIVATE_KEY")
    chapa_webhook_secret: str = Field("", alias="CHAPA_WEBHOOK_SECRET")
    chapa_environment: str = Field("test", alias="CHAPA_ENVIRONMENT")
    default_currency: str = Field("ETB", alias="DEFAULT_CURRENCY")

    # ---- Telegram ----
    telegram_bot_token: str = Field("", alias="TELEGRAM_BOT_TOKEN")
    telegram_bot_username: str = Field("", alias="TELEGRAM_BOT_USERNAME")
    telegram_init_data_max_age: int = Field(300, alias="TELEGRAM_INIT_DATA_MAX_AGE")
    # Compared against Telegram's `X-Telegram-Bot-Api-Secret-Token` header (set via setWebhook)
    # so the bot webhook can't be hit by anyone who merely guesses its URL.
    telegram_webhook_secret: str = Field("", alias="TELEGRAM_WEBHOOK_SECRET")

    # ---- Auction defaults (seed values for platform_settings, not live config) ----
    default_bid_precision: int = Field(2, alias="DEFAULT_BID_PRECISION")
    default_auction_duration_hours: int = Field(72, alias="DEFAULT_AUCTION_DURATION_HOURS")
    default_participation_fee: Decimal = Field(Decimal("50.00"), alias="DEFAULT_PARTICIPATION_FEE")

    # ---- Storage ----
    storage_provider: str = Field("s3", alias="STORAGE_PROVIDER")
    storage_bucket: str = Field("", alias="STORAGE_BUCKET")
    storage_access_key: str = Field("", alias="STORAGE_ACCESS_KEY")
    storage_secret_key: str = Field("", alias="STORAGE_SECRET_KEY")
    storage_endpoint_url: str = Field("", alias="STORAGE_ENDPOINT_URL")
    storage_region: str = Field("us-east-1", alias="STORAGE_REGION")

    # ---- Monitoring ----
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    sentry_dsn: str = Field("", alias="SENTRY_DSN")

    # ---- Celery ----
    celery_broker_url: str = Field("redis://localhost:6379/1", alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field("redis://localhost:6379/2", alias="CELERY_RESULT_BACKEND")

    @field_validator("app_env")
    @classmethod
    def _validate_env(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}, got {v!r}")
        return v

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def trusted_proxy_networks(self) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
        return _parse_cidr_list(self.trusted_proxy_cidrs)

    @property
    def admin_allowed_networks(self) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
        return _parse_cidr_list(self.admin_allowed_cidrs)

    @model_validator(mode="after")
    def _enforce_production_safety(self) -> Settings:
        """Fail fast on insecure defaults reaching a production boot.

        Brief rule: never silently fall back to insecure production defaults
        (docs/security.md §8).
        """
        if not self.is_production:
            return self

        if self.app_debug:
            raise ValueError("APP_DEBUG must be false when APP_ENV=production")

        lowered_secret = self.secret_key.lower()
        if len(self.secret_key) < 32 or any(p in lowered_secret for p in _INSECURE_SECRET_PATTERNS):
            raise ValueError(
                "SECRET_KEY looks like a placeholder or is too short for production use"
            )

        if not self.chapa_private_key or not self.chapa_webhook_secret:
            raise ValueError("CHAPA_PRIVATE_KEY and CHAPA_WEBHOOK_SECRET are required in production")

        if self.chapa_environment == "live" and not re.match(
            r"^CHAPA_LIVE_", self.chapa_private_key
        ):
            raise ValueError(
                "CHAPA_ENVIRONMENT=live but CHAPA_PRIVATE_KEY does not look like a live key"
            )

        if not self.telegram_bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required in production")

        if self.admin_access_restriction_enabled and not self.admin_allowed_networks:
            raise ValueError(
                "ADMIN_ACCESS_RESTRICTION_ENABLED is true but ADMIN_ALLOWED_CIDRS is empty"
            )

        lowered_admin_key = self.admin_api_key.lower()
        if len(self.admin_api_key) < 32 or any(p in lowered_admin_key for p in _INSECURE_SECRET_PATTERNS):
            raise ValueError("ADMIN_API_KEY looks like a placeholder or is too short for production use")

        return self


def _parse_cidr_list(raw: str) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        networks.append(ipaddress.ip_network(chunk, strict=False))
    return networks


@lru_cache
def get_settings() -> Settings:
    return Settings()
