"""Expired-session cleanup — docs/architecture.md §6."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import delete

from app.core.logging import get_logger
from app.modules.users.models import UserSession
from app.workers.celery_app import celery_app
from app.workers.db import worker_session

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.cleanup.cleanup_expired_sessions")  # type: ignore[misc]
def cleanup_expired_sessions() -> int:
    """Deletes refresh-token session rows whose `expires_at` has already passed. Still-valid
    sessions (even if revoked) are left alone — this is pure housekeeping, not a security
    control (revocation itself happens immediately at logout/rotation, not here)."""
    now = datetime.now(UTC)
    with worker_session() as session:
        result = session.execute(delete(UserSession).where(UserSession.expires_at < now))
        count = result.rowcount

    if count:
        logger.info("sessions.cleaned_up", count=count)
    return count
