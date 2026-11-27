"""Celery application: scheduled auction lifecycle transitions + settlement + payment
reconciliation + session cleanup. See docs/architecture.md §6.

In-app notifications (app/modules/notifications) are written synchronously inside the same
transaction as the event that produces them (e.g. settlement) rather than dispatched via a
background task — there's no external delivery channel yet to justify the outbox pattern
(docs/assumptions.md).
"""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "zbid",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.tasks.auction_lifecycle",
        "app.workers.tasks.payment_reconciliation",
        "app.workers.tasks.cleanup",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
)

celery_app.conf.beat_schedule = {
    "open-scheduled-auctions": {
        "task": "app.workers.tasks.auction_lifecycle.open_due_auctions",
        "schedule": 15.0,
    },
    "close-and-settle-auctions": {
        "task": "app.workers.tasks.auction_lifecycle.close_due_auctions",
        "schedule": 15.0,
    },
    "reconcile-pending-payments": {
        "task": "app.workers.tasks.payment_reconciliation.reconcile_pending_payments",
        "schedule": crontab(minute="*/5"),
    },
    "expire-stale-payments": {
        "task": "app.workers.tasks.payment_reconciliation.expire_stale_payments",
        "schedule": crontab(minute="*/5"),
    },
    "cleanup-expired-sessions": {
        "task": "app.workers.tasks.cleanup.cleanup_expired_sessions",
        "schedule": crontab(hour="*/1"),
    },
}
