"""Payment orchestration — docs/payment-flow.md.

This is the only module auction/bidding code talks to for anything payment-related (see
provider.py's docstring). `verify_and_apply` is the single codepath both the webhook handler
and the return_url polling endpoint use — there is no second implementation that could
disagree about what state a payment is in (docs/payment-flow.md §6).
"""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.domain.payment_verification import decide
from app.modules.auctions.models import Auction, AuctionParticipant
from app.modules.payments import repository as payments_repo
from app.modules.payments.models import FinancialLedgerEntry, Payment
from app.modules.payments.provider import PaymentProvider
from app.modules.users.models import User

_PAYMENT_EXPIRY_MINUTES = 30
TERMINAL_PAYMENT_STATUSES = {"SUCCESS", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"}


def _generate_internal_reference() -> str:
    return f"zbid_{secrets.token_urlsafe(24)}"


async def initiate_participation_payment(
    session: AsyncSession,
    *,
    user: User,
    auction: Auction,
    provider: PaymentProvider,
    settings: Settings,
) -> Payment:
    """Creates (or returns the existing open) payment for one user joining one auction.

    Re-validates the amount from the auction itself — never a client-supplied value
    (docs/payment-flow.md §4 step 2).
    """
    existing_stmt = select(Payment).where(
        Payment.user_id == user.id,
        Payment.purpose == "AUCTION_PARTICIPATION",
        Payment.purpose_ref_id == str(auction.id),
        Payment.status.in_(["CREATED", "PENDING", "PROCESSING"]),
    )
    existing = (await session.execute(existing_stmt)).scalar_one_or_none()
    if existing is not None:
        return existing

    internal_reference = _generate_internal_reference()
    payment = await payments_repo.create_payment(
        session,
        user_id=user.id,
        purpose="AUCTION_PARTICIPATION",
        purpose_ref_id=str(auction.id),
        amount=auction.participation_fee,
        currency=auction.currency,
        internal_reference=internal_reference,
        expires_at=datetime.now(UTC) + timedelta(minutes=_PAYMENT_EXPIRY_MINUTES),
    )
    await payments_repo.record_payment_event(
        session, payment_id=payment.id, event_type="INITIALIZED", raw_payload={}
    )

    try:
        result = await provider.initialize(
            amount=auction.participation_fee,
            currency=auction.currency,
            merchant_reference=internal_reference,
            customer_email=user.email,
            customer_phone=user.phone,
            callback_url=f"{settings.api_base_url}/webhooks/chapa",
            return_url=f"{settings.app_url}/payments/{internal_reference}/result",
            title=auction.title,
            description=f"Participation fee for {auction.title}",
        )
    except Exception as exc:
        await payments_repo.record_payment_event(
            session,
            payment_id=payment.id,
            event_type="INITIALIZE_FAILED",
            raw_payload={"error": str(exc)},
        )
        await session.commit()
        raise

    payment.checkout_url = result.checkout_url
    payment.provider_reference = result.provider_reference
    payment.status = "PENDING"
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="STATE_CHANGED",
        raw_payload={"to_status": "PENDING"},
    )
    await session.commit()
    return payment


async def _grant_participation(session: AsyncSession, payment: Payment) -> None:
    assert payment.purpose == "AUCTION_PARTICIPATION" and payment.purpose_ref_id is not None
    auction_id = uuid.UUID(payment.purpose_ref_id)

    participant_stmt = (
        select(AuctionParticipant)
        .where(
            AuctionParticipant.auction_id == auction_id,
            AuctionParticipant.user_id == payment.user_id,
        )
        .with_for_update()
    )
    participant = (await session.execute(participant_stmt)).scalar_one_or_none()
    if participant is None:
        participant = AuctionParticipant(
            auction_id=auction_id, user_id=payment.user_id, status="ELIGIBLE", payment_id=payment.id
        )
        session.add(participant)
        await session.flush()
    elif participant.status != "ELIGIBLE":
        participant.status = "ELIGIBLE"
        participant.payment_id = payment.id

    session.add(
        FinancialLedgerEntry(
            entry_type="PARTICIPATION_FEE_CREDIT",
            amount=payment.amount,
            currency=payment.currency,
            user_id=payment.user_id,
            payment_id=payment.id,
            reference_type="auction_participants",
            reference_id=str(participant.id),
            created_at=datetime.now(UTC),
        )
    )


async def verify_and_apply(
    session: AsyncSession, *, internal_reference: str, provider: PaymentProvider
) -> Payment:
    """Authoritative verification path (docs/payment-flow.md §5-6). Locks the payment row
    first so concurrent callers (webhook + return_url poll) can't race each other into double
    -crediting; re-checks terminal status under the lock before doing anything else."""
    stmt = (
        select(Payment).where(Payment.internal_reference == internal_reference).with_for_update()
    )
    payment = (await session.execute(stmt)).scalar_one_or_none()
    if payment is None:
        raise NotFoundError("Payment not found")

    if payment.status in TERMINAL_PAYMENT_STATUSES:
        return payment

    result = await provider.verify(internal_reference)
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="VERIFIED",
        raw_payload={
            "provider_status": result.provider_status,
            "amount": str(result.amount),
            "currency": result.currency,
            "merchant_reference": result.merchant_reference,
        },
    )

    outcome = decide(
        current_status=payment.status,
        payment_amount=payment.amount,
        payment_currency=payment.currency,
        payment_internal_reference=payment.internal_reference,
        provider_is_successful=result.is_successful,
        provider_status=result.provider_status,
        provider_amount=result.amount,
        provider_currency=result.currency,
        provider_merchant_reference=result.merchant_reference,
    )

    if outcome.event_type != "NO_CHANGE":
        await payments_repo.record_payment_event(
            session,
            payment_id=payment.id,
            event_type=outcome.event_type,
            raw_payload={
                "to_status": outcome.new_status,
                "provider_amount": str(result.amount),
                "provider_currency": result.currency,
            },
        )

    if outcome.new_status != payment.status:
        payment.status = outcome.new_status
        if outcome.new_status in TERMINAL_PAYMENT_STATUSES:
            payment.completed_at = datetime.now(UTC)

    if outcome.grant_participation:
        if result.provider_reference:
            payment.provider_reference = result.provider_reference
        await _grant_participation(session, payment)

    await session.commit()
    return payment


async def get_payment_for_user(
    session: AsyncSession, payment_id: uuid.UUID, *, user_id: uuid.UUID
) -> Payment:
    payment = await payments_repo.get_by_id(session, payment_id)
    if payment is None or payment.user_id != user_id:
        raise NotFoundError("Payment not found")
    return payment


async def get_payment_by_reference_for_user(
    session: AsyncSession, internal_reference: str, *, user_id: uuid.UUID
) -> Payment:
    payment = await payments_repo.get_by_internal_reference(session, internal_reference)
    if payment is None or payment.user_id != user_id:
        raise NotFoundError("Payment not found")
    return payment
