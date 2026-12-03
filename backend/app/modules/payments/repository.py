from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import FinancialLedgerEntry, Payment, PaymentEvent, WebhookEvent

_SECRET_KEY_FRAGMENTS = ("secret", "private_key", "authorization", "token", "password")


def _redact(payload: dict[str, Any]) -> dict[str, Any]:
    def _redact_value(key: str, value: Any) -> Any:
        if any(fragment in key.lower() for fragment in _SECRET_KEY_FRAGMENTS):
            return "***REDACTED***"
        if isinstance(value, dict):
            return {k: _redact_value(k, v) for k, v in value.items()}
        return value

    return {k: _redact_value(k, v) for k, v in payload.items()}


async def create_payment(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    purpose: str,
    purpose_ref_id: str,
    amount: Decimal,
    currency: str,
    internal_reference: str,
    expires_at: datetime,
) -> Payment:
    payment = Payment(
        user_id=user_id,
        purpose=purpose,
        purpose_ref_id=purpose_ref_id,
        amount=amount,
        currency=currency,
        internal_reference=internal_reference,
        expires_at=expires_at,
    )
    session.add(payment)
    await session.flush()
    return payment


async def get_by_internal_reference(session: AsyncSession, reference: str) -> Payment | None:
    stmt = select(Payment).where(Payment.internal_reference == reference)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_by_id(session: AsyncSession, payment_id: uuid.UUID) -> Payment | None:
    stmt = select(Payment).where(Payment.id == payment_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_by_purpose_ref(
    session: AsyncSession, *, user_id: uuid.UUID, purpose: str, purpose_ref_id: str
) -> Payment | None:
    stmt = select(Payment).where(
        Payment.user_id == user_id,
        Payment.purpose == purpose,
        Payment.purpose_ref_id == purpose_ref_id,
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def list_for_user(
    session: AsyncSession, user_id: uuid.UUID, *, limit: int, offset: int
) -> list[Payment]:
    stmt = (
        select(Payment)
        .where(Payment.user_id == user_id)
        .order_by(Payment.initiated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_payments(
    session: AsyncSession,
    *,
    status: str | None,
    purpose: str | None,
    user_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> tuple[list[Payment], int]:
    filters = []
    if status:
        filters.append(Payment.status == status)
    if purpose:
        filters.append(Payment.purpose == purpose)
    if user_id:
        filters.append(Payment.user_id == user_id)

    count_stmt = select(func.count()).select_from(Payment)
    for f in filters:
        count_stmt = count_stmt.where(f)
    total = (await session.execute(count_stmt)).scalar_one()

    stmt = select(Payment).order_by(Payment.initiated_at.desc()).limit(limit).offset(offset)
    for f in filters:
        stmt = stmt.where(f)
    payments = list((await session.execute(stmt)).scalars().all())
    return payments, total


async def list_events_for_payment(session: AsyncSession, payment_id: uuid.UUID) -> list[PaymentEvent]:
    stmt = (
        select(PaymentEvent)
        .where(PaymentEvent.payment_id == payment_id)
        .order_by(PaymentEvent.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def list_ledger_entries_for_payment(
    session: AsyncSession, payment_id: uuid.UUID
) -> list[FinancialLedgerEntry]:
    stmt = (
        select(FinancialLedgerEntry)
        .where(FinancialLedgerEntry.payment_id == payment_id)
        .order_by(FinancialLedgerEntry.created_at.asc())
    )
    return list((await session.execute(stmt)).scalars().all())


async def record_payment_event(
    session: AsyncSession, *, payment_id: uuid.UUID, event_type: str, raw_payload: dict[str, Any]
) -> None:
    session.add(
        PaymentEvent(payment_id=payment_id, event_type=event_type, raw_payload=_redact(raw_payload))
    )


async def try_record_webhook_delivery(session: AsyncSession, *, signature_hash: str) -> bool:
    """Returns True if this is a new delivery (row inserted), False if it's a duplicate.

    The unique constraint on `signature_hash` is the actual guarantee (docs/database.md); this
    function just gives callers a clean boolean instead of having to catch IntegrityError
    themselves.
    """
    nested = await session.begin_nested()
    try:
        session.add(
            WebhookEvent(provider="CHAPA", signature_hash=signature_hash, received_at=datetime.now(UTC))
        )
        await session.flush()
    except IntegrityError:
        await nested.rollback()
        return False
    else:
        await nested.commit()
        return True
