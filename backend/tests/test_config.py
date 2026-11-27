from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings

_BASE_ENV = {
    "DATABASE_URL": "postgresql+asyncpg://u:p@localhost/db",
    "DATABASE_URL_SYNC": "postgresql+psycopg://u:p@localhost/db",
}


def _settings(**overrides: str | bool) -> Settings:
    env = {**_BASE_ENV, **{k: str(v) for k, v in overrides.items()}}
    return Settings(_env_file=None, **env)  # type: ignore[call-arg, arg-type]


def test_rejects_debug_true_in_production():
    with pytest.raises(ValidationError, match="APP_DEBUG"):
        _settings(
            APP_ENV="production",
            APP_DEBUG=True,
            SECRET_KEY="a" * 40,
            CHAPA_PRIVATE_KEY="CHAPA_LIVE_x",
            CHAPA_WEBHOOK_SECRET="whsec",
            CHAPA_ENVIRONMENT="live",
            TELEGRAM_BOT_TOKEN="token",
            ADMIN_ALLOWED_CIDRS="10.0.0.0/8",
        )


def test_rejects_placeholder_secret_in_production():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        _settings(
            APP_ENV="production",
            APP_DEBUG=False,
            SECRET_KEY="changeme",
            CHAPA_PRIVATE_KEY="CHAPA_LIVE_x",
            CHAPA_WEBHOOK_SECRET="whsec",
            CHAPA_ENVIRONMENT="live",
            TELEGRAM_BOT_TOKEN="token",
            ADMIN_ALLOWED_CIDRS="10.0.0.0/8",
        )


def test_rejects_missing_admin_cidrs_when_restriction_enabled():
    with pytest.raises(ValidationError, match="ADMIN_ALLOWED_CIDRS"):
        _settings(
            APP_ENV="production",
            APP_DEBUG=False,
            SECRET_KEY="a" * 40,
            CHAPA_PRIVATE_KEY="CHAPA_LIVE_x",
            CHAPA_WEBHOOK_SECRET="whsec",
            CHAPA_ENVIRONMENT="live",
            TELEGRAM_BOT_TOKEN="token",
            ADMIN_ACCESS_RESTRICTION_ENABLED=True,
            ADMIN_ALLOWED_CIDRS="",
        )


def test_accepts_valid_production_config():
    settings = _settings(
        APP_ENV="production",
        APP_DEBUG=False,
        SECRET_KEY="a" * 40,
        CHAPA_PRIVATE_KEY="CHAPA_LIVE_x",
        CHAPA_WEBHOOK_SECRET="whsec",
        CHAPA_ENVIRONMENT="live",
        TELEGRAM_BOT_TOKEN="token",
        ADMIN_ALLOWED_CIDRS="10.0.0.0/8",
    )
    assert settings.is_production


def test_development_allows_insecure_defaults():
    settings = _settings(APP_ENV="development", SECRET_KEY="changeme")
    assert not settings.is_production
