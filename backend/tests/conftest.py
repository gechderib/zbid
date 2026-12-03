from __future__ import annotations

import os

# These are a last-resort fallback, not a recommended target: point DATABASE_URL/REDIS_URL
# (exported before pytest runs) at a disposable Postgres/Redis dedicated to the test run —
# never at docker-compose.yml's live `postgres`/`redis` services. Those are shared with the
# actually-running `celery_worker`/`celery_beat`, which independently open/close/settle
# auctions in the background; several integration tests here backdate timestamps so they can
# deterministically drive an auction through its lifecycle themselves, which races against
# that live worker if pointed at the same database (see README's "Backend tests" section).
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("APP_DEBUG", "true")
os.environ.setdefault("SECRET_KEY", "test-only-secret-not-for-production-use-0123456789")
os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://zbid:zbid@localhost:5432/zbid_test"
)
os.environ.setdefault(
    "DATABASE_URL_SYNC", "postgresql+psycopg://zbid:zbid@localhost:5432/zbid_test"
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
# The test client's "IP" is the same synthetic address for every request, so a realistic
# per-IP login rate limit would make unrelated tests interfere with each other. This is a
# forced override, not setdefault: when the suite runs inside the real dev container (which
# loads the real .env via docker-compose's env_file), the ambient RATE_LIMIT_LOGIN_PER_MINUTE
# is a production-realistic value (e.g. 5/min) that setdefault would leave in place, and the
# test suite's own login-heavy tests would then trip it against each other.
os.environ["RATE_LIMIT_LOGIN_PER_MINUTE"] = "1000"
# Forced for the same reason: tests/integration/test_payments.py computes webhook HMAC
# signatures against this exact literal, so it must win over whatever CHAPA_WEBHOOK_SECRET
# happens to be set in a real .env when the suite runs inside the dev container.
os.environ["CHAPA_WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ.setdefault("CHAPA_PRIVATE_KEY", "CHAPA_TEST_dummy")
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "dummy")
# Forced for the same reason as CHAPA_WEBHOOK_SECRET above: tests compute the webhook secret
# header against this exact literal.
os.environ["TELEGRAM_WEBHOOK_SECRET"] = "test-telegram-webhook-secret"
# Forced for the same reason: every admin-endpoint test sends this exact literal as the
# X-Admin-Api-Key header (tests/integration/helpers.py::auth_header) — it must win over
# whatever real ADMIN_API_KEY happens to be set in the dev container's actual .env.
os.environ["ADMIN_API_KEY"] = "test-only-admin-api-key-not-for-production-0123456789"

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def fake_provider(app):
    """Stands in for real Chapa network calls — shared by every integration test that needs a
    payment to succeed (which, now that every bid costs its own service fee, is most of them)."""
    from app.modules.payments.dependencies import get_payment_provider
    from tests.integration.helpers import FakePaymentProvider

    provider = FakePaymentProvider()
    app.dependency_overrides[get_payment_provider] = lambda: provider
    yield provider
    app.dependency_overrides.pop(get_payment_provider, None)


@pytest.fixture(autouse=True)
async def _reset_async_io_singletons():
    """pytest-asyncio gives each test function its own event loop, but app/db/session.py's
    engine and app/core/redis.py's client are process-level singletons whose pooled
    connections are bound to whichever loop first used them. Without this, the second async
    test to touch the DB/Redis fails with "attached to a different loop". Disposing after
    each test forces a fresh connection (bound to the next test's loop) on next use.
    """
    yield

    from app.core.redis import get_redis
    from app.db.session import engine

    await engine.dispose()
    await get_redis().aclose()
    get_redis.cache_clear()
