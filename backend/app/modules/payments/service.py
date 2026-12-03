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
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationAppError,
)
from app.domain.money import quantize
from app.domain.payment_verification import decide
from app.domain.phone import normalize_ethiopian_phone
from app.modules.admin.audit import write_audit_log
from app.modules.auctions import repository as auctions_repo
from app.modules.auctions.models import Auction, AuctionParticipant, AuctionResult
from app.modules.bidding.service import _place_bid
from app.modules.payments import repository as payments_repo
from app.modules.payments.models import FinancialLedgerEntry, Payment
from app.modules.payments.provider import PaymentMethod, PaymentProvider, VerifyResult
from app.modules.payments.schemas import (
    AdminPaymentDetailRead,
    AdminPaymentListResponse,
    AdminPaymentRead,
    LedgerEntryRead,
    PaymentEventRead,
)
from app.modules.users.models import User

_PAYMENT_EXPIRY_MINUTES = 30
TERMINAL_PAYMENT_STATUSES = {"SUCCESS", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"}


async def list_direct_charge_methods(provider: PaymentProvider) -> list[PaymentMethod]:
    return await provider.list_direct_charge_methods()


def _generate_internal_reference() -> str:
    # <=20 chars: direct charge's `merchant_reference` is capped at 20 by Chapa
    # (docs.chapa.global/docs/v2/direct-charge/initiate-payment), and this is sent as exactly
    # that for every provider call — hosted checkout and direct charge alike — so it has to
    # fit the tighter of the two limits even though only direct charge enforces it.
    return f"zb{secrets.token_urlsafe(12)}"


async def _resolve_existing_bid_fee_payment(
    session: AsyncSession, *, user: User, auction: Auction, payment_method: str | None
) -> Payment | None:
    """Shared by both the hosted-checkout and direct-charge initiation paths. Returns a
    still-usable payment to resume (e.g. the user's own retry, or a response that never made
    it back to the client — never charge twice for one logical attempt), or `None` once any
    dead attempt (the provider call never actually completed — e.g. Chapa rejected the
    request) has been marked FAILED so it can't block a fresh one.

    `payment_method` is `None` for a hosted-checkout request, or the slug for a direct-charge
    one — this must match the existing payment's own `payment_method`, or it's a genuinely
    different payment attempt (different method, or hosted vs. direct charge) that just happens
    to share the same user+auction, not a retry of this one. A real provider call may already
    be in flight for it, so it's surfaced as a conflict rather than silently handed back (wrong
    kind entirely) or silently superseded (could double-charge if that other attempt also
    succeeds)."""
    existing_stmt = select(Payment).where(
        Payment.user_id == user.id,
        Payment.purpose == "BID_FEE",
        Payment.purpose_ref_id == str(auction.id),
        Payment.status.in_(["CREATED", "PENDING", "PROCESSING"]),
    )
    existing = (await session.execute(existing_stmt)).scalar_one_or_none()
    if existing is None:
        return None
    if existing.provider_reference:
        if existing.payment_method != payment_method:
            raise ConflictError(
                "You already have a payment in progress for this draw with a different "
                "payment method. Wait for it to complete or expire before trying another."
            )
        return existing
    existing.status = "FAILED"
    existing.completed_at = datetime.now(UTC)
    await payments_repo.record_payment_event(
        session,
        payment_id=existing.id,
        event_type="STATE_CHANGED",
        raw_payload={"to_status": "FAILED", "reason": "superseded_by_retry"},
    )
    return None


async def initiate_bid_fee_payment(
    session: AsyncSession,
    *,
    user: User,
    auction: Auction,
    amounts: list[Decimal],
    provider: PaymentProvider,
    settings: Settings,
) -> Payment:
    """Every bid costs its own service fee, so this always charges
    `auction.participation_fee * len(amounts)` — there is no free bid and no separate one-time
    "join" fee. The bids themselves are only created once this payment is confirmed
    (`_grant_bid_fee`, below) — never at request time.
    """
    existing = await _resolve_existing_bid_fee_payment(
        session, user=user, auction=auction, payment_method=None
    )
    if existing is not None:
        return existing

    total_amount = auction.participation_fee * len(amounts)
    internal_reference = _generate_internal_reference()
    payment = await payments_repo.create_payment(
        session,
        user_id=user.id,
        purpose="BID_FEE",
        purpose_ref_id=str(auction.id),
        amount=total_amount,
        currency=auction.currency,
        internal_reference=internal_reference,
        expires_at=datetime.now(UTC) + timedelta(minutes=_PAYMENT_EXPIRY_MINUTES),
    )
    payment.pending_bid_amounts = [str(a) for a in amounts]
    await payments_repo.record_payment_event(
        session, payment_id=payment.id, event_type="INITIALIZED", raw_payload={}
    )

    try:
        result = await provider.initialize(
            amount=total_amount,
            currency=auction.currency,
            merchant_reference=internal_reference,
            customer_email=user.email,
            customer_phone=normalize_ethiopian_phone(user.phone) if user.phone else None,
            callback_url=f"{settings.api_base_url}/webhooks/chapa",
            return_url=f"{settings.app_url}/payments/{internal_reference}/result",
            title=auction.title,
            description=f"Service fee for {len(amounts)} bid(s) on {auction.title}",
        )
    except Exception as exc:
        payment.status = "FAILED"
        payment.completed_at = datetime.now(UTC)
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


async def initiate_bid_fee_direct_charge(
    session: AsyncSession,
    *,
    user: User,
    auction: Auction,
    amounts: list[Decimal],
    payment_method: str,
    customer_phone: str,
    provider: PaymentProvider,
    settings: Settings,
) -> Payment:
    """Direct charge (docs.chapa.global/docs/v2/direct-charge/initiate-payment) — pays in app,
    with no redirect to a hosted page. The returned payment has no `checkout_url`; the caller
    uses `direct_charge_auth_type` instead to decide whether to poll
    `validate_direct_charge_payment` (a USSD-style method) or prompt for an OTP first."""
    existing = await _resolve_existing_bid_fee_payment(
        session, user=user, auction=auction, payment_method=payment_method
    )
    if existing is not None:
        return existing

    total_amount = auction.participation_fee * len(amounts)
    internal_reference = _generate_internal_reference()
    payment = await payments_repo.create_payment(
        session,
        user_id=user.id,
        purpose="BID_FEE",
        purpose_ref_id=str(auction.id),
        amount=total_amount,
        currency=auction.currency,
        internal_reference=internal_reference,
        expires_at=datetime.now(UTC) + timedelta(minutes=_PAYMENT_EXPIRY_MINUTES),
    )
    payment.pending_bid_amounts = [str(a) for a in amounts]
    payment.payment_method = payment_method
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="INITIALIZED",
        raw_payload={"payment_method": payment_method},
    )

    try:
        result = await provider.initiate_direct_charge(
            payment_method=payment_method,
            amount=total_amount,
            currency=auction.currency,
            customer_phone=normalize_ethiopian_phone(customer_phone),
            customer_email=user.email,
            merchant_reference=internal_reference,
            callback_url=f"{settings.api_base_url}/webhooks/chapa",
            return_url=f"{settings.app_url}/payments/{internal_reference}/result",
            idempotency_key=internal_reference,
        )
    except Exception as exc:
        payment.status = "FAILED"
        payment.completed_at = datetime.now(UTC)
        await payments_repo.record_payment_event(
            session,
            payment_id=payment.id,
            event_type="INITIALIZE_FAILED",
            raw_payload={"error": str(exc)},
        )
        await session.commit()
        raise

    payment.provider_reference = result.provider_reference
    payment.direct_charge_auth_type = result.auth_type
    payment.status = "PENDING"
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="STATE_CHANGED",
        raw_payload={"to_status": "PENDING"},
    )
    await session.commit()
    return payment


async def _grant_bid_fee(session: AsyncSession, payment: Payment) -> None:
    assert payment.purpose == "BID_FEE" and payment.purpose_ref_id is not None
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
    else:
        participant.payment_id = payment.id

    session.add(
        FinancialLedgerEntry(
            entry_type="BID_FEE_CREDIT",
            amount=payment.amount,
            currency=payment.currency,
            user_id=payment.user_id,
            payment_id=payment.id,
            reference_type="auction_participants",
            reference_id=str(participant.id),
            created_at=datetime.now(UTC),
        )
    )

    # Places each bid this payment covered. `_place_bid` raises before ever flushing, so one
    # amount failing (e.g. the auction closed, or a concurrent batch already filled the
    # max-bids-per-user cap) can't leave this transaction aborted or block the others — the
    # payment is still confirmed either way, since the money has genuinely been collected.
    pending_amounts = payment.pending_bid_amounts or []
    payment.pending_bid_amounts = None
    auction = await auctions_repo.get_by_id(session, auction_id)
    for raw_amount in pending_amounts:
        amount = Decimal(raw_amount)
        try:
            if auction is not None and auction.rule_snapshot is not None:
                # The column is Numeric(14, 4) regardless of this auction's own precision, so
                # the value that round-tripped through storage always comes back zero-padded
                # to 4 places — re-quantize to what the user actually typed before re-validating
                # it, or `_validate_amount`'s at-most-N-places check would reject its own value.
                amount = quantize(amount, auction.rule_snapshot.bid_precision)
            await _place_bid(
                session, auction_id=auction_id, user_id=payment.user_id, amount=amount
            )
        except (ConflictError, ForbiddenError, ValidationAppError, NotFoundError):
            continue


async def initiate_claim_payment(
    session: AsyncSession,
    *,
    user: User,
    auction: Auction,
    result: AuctionResult,
    provider: PaymentProvider,
    settings: Settings,
) -> Payment:
    """The winner's post-settlement payment for their own winning bid amount
    (docs/payment-flow.md §8) — created (unpaid, no checkout yet) by settlement itself
    (`workers/tasks/auction_lifecycle.py::settle_auction`); this only ever generates/refreshes
    the actual Chapa checkout for it, lazily, since the claim window can be days long and a
    Chapa session shouldn't sit around unused anywhere near that."""
    stmt = select(Payment).where(
        Payment.user_id == user.id,
        Payment.purpose == "PRIZE_CLAIM",
        Payment.purpose_ref_id == str(auction.id),
    )
    payment = (await session.execute(stmt)).scalar_one_or_none()
    if payment is None:
        raise NotFoundError("There's no prize claim to pay for this draw")

    if payment.status == "SUCCESS":
        raise ConflictError("You've already claimed this prize")
    if payment.status in TERMINAL_PAYMENT_STATUSES:
        raise ConflictError("The claim window for this prize has passed")

    if payment.checkout_url:
        return payment

    try:
        init_result = await provider.initialize(
            amount=payment.amount,
            currency=payment.currency,
            merchant_reference=payment.internal_reference,
            customer_email=user.email,
            customer_phone=normalize_ethiopian_phone(user.phone) if user.phone else None,
            callback_url=f"{settings.api_base_url}/webhooks/chapa",
            return_url=f"{settings.app_url}/payments/{payment.internal_reference}/result",
            title=auction.title,
            description=f"Winning bid payment to claim: {auction.title}",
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

    payment.checkout_url = init_result.checkout_url
    payment.provider_reference = init_result.provider_reference
    payment.status = "PENDING"
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="STATE_CHANGED",
        raw_payload={"to_status": "PENDING"},
    )
    await session.commit()
    return payment


async def _grant_claim(session: AsyncSession, payment: Payment) -> None:
    assert payment.purpose == "PRIZE_CLAIM"
    session.add(
        FinancialLedgerEntry(
            entry_type="PRIZE_CLAIM_PAYMENT_CREDIT",
            amount=payment.amount,
            currency=payment.currency,
            user_id=payment.user_id,
            payment_id=payment.id,
            reference_type="auctions",
            reference_id=payment.purpose_ref_id,
            created_at=datetime.now(UTC),
        )
    )


async def _apply_verify_result(session: AsyncSession, payment: Payment, result: VerifyResult) -> Payment:
    """The one place a `VerifyResult` (from `verify()`, `validate_direct_charge()` — anywhere)
    actually gets turned into a payment-state change and a grant — shared by `verify_and_apply`
    and `validate_direct_charge_payment` so neither can disagree about what a given result
    means (docs/payment-flow.md §6). Caller must already hold the payment row's lock."""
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
        if payment.purpose == "BID_FEE":
            await _grant_bid_fee(session, payment)
        elif payment.purpose == "PRIZE_CLAIM":
            await _grant_claim(session, payment)

    await session.commit()
    return payment


async def verify_and_apply(
    session: AsyncSession, *, internal_reference: str, provider: PaymentProvider
) -> Payment:
    """Authoritative verification path (docs/payment-flow.md §5-6) for a hosted-checkout
    payment — the webhook and the return_url poll both call this. Locks the payment row first
    so concurrent callers can't race each other into double-crediting; re-checks terminal
    status under the lock before doing anything else."""
    stmt = (
        select(Payment).where(Payment.internal_reference == internal_reference).with_for_update()
    )
    payment = (await session.execute(stmt)).scalar_one_or_none()
    if payment is None:
        raise NotFoundError("Payment not found")

    if payment.status in TERMINAL_PAYMENT_STATUSES:
        return payment

    result = await provider.verify(internal_reference)
    return await _apply_verify_result(session, payment, result)


async def validate_direct_charge_payment(
    session: AsyncSession, *, internal_reference: str, otp: str | None, provider: PaymentProvider
) -> Payment:
    """The direct-charge counterpart to `verify_and_apply` — call with no `otp` to poll a
    USSD-style method (has the customer approved the prompt yet?), or once with the code they
    were sent for an OTP-style method. Same locking/idempotency guarantees as above."""
    stmt = (
        select(Payment).where(Payment.internal_reference == internal_reference).with_for_update()
    )
    payment = (await session.execute(stmt)).scalar_one_or_none()
    if payment is None:
        raise NotFoundError("Payment not found")
    if payment.payment_method is None or payment.provider_reference is None:
        raise ConflictError("This payment was not started as a direct charge")

    if payment.status in TERMINAL_PAYMENT_STATUSES:
        return payment

    result = await provider.validate_direct_charge(
        provider_reference=payment.provider_reference,
        payment_method=payment.payment_method,
        otp=otp,
    )
    return await _apply_verify_result(session, payment, result)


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


# ---- Admin ----


async def list_admin_payments(
    session: AsyncSession,
    *,
    status: str | None,
    purpose: str | None,
    user_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> AdminPaymentListResponse:
    payments, total = await payments_repo.list_payments(
        session, status=status, purpose=purpose, user_id=user_id, limit=limit, offset=offset
    )
    items = [AdminPaymentRead.model_validate(p) for p in payments]
    return AdminPaymentListResponse(items=items, total=total)


async def get_admin_payment_detail(
    session: AsyncSession, payment_id: uuid.UUID
) -> AdminPaymentDetailRead:
    payment = await payments_repo.get_by_id(session, payment_id)
    if payment is None:
        raise NotFoundError("Payment not found")
    events = await payments_repo.list_events_for_payment(session, payment_id)
    ledger_entries = await payments_repo.list_ledger_entries_for_payment(session, payment_id)
    base = AdminPaymentRead.model_validate(payment)
    return AdminPaymentDetailRead(
        **base.model_dump(),
        events=[PaymentEventRead.model_validate(e) for e in events],
        ledger_entries=[LedgerEntryRead.model_validate(entry) for entry in ledger_entries],
    )


async def reconcile_payment(
    session: AsyncSession, payment_id: uuid.UUID, *, provider: PaymentProvider
) -> Payment:
    """Manually re-runs the same verify-and-apply codepath the webhook and return_url poll use
    for this one payment — for when both of those have failed to land (e.g. a webhook delivery
    was lost and the customer never revisited the result page)."""
    payment = await payments_repo.get_by_id(session, payment_id)
    if payment is None:
        raise NotFoundError("Payment not found")
    if payment.provider_reference is None:
        raise ConflictError("This payment was never actually initiated with the provider")
    return await verify_and_apply(session, internal_reference=payment.internal_reference, provider=provider)


async def refund_payment(
    session: AsyncSession, payment_id: uuid.UUID, *, actor_id: uuid.UUID, reason: str | None
) -> Payment:
    """Records a refund in our own ledger and marks the payment REFUNDED — this does NOT call
    Chapa's API (no refund endpoint is implemented in `integrations/chapa/client.py`), so the
    actual money movement back to the customer has to happen separately, through Chapa's own
    dashboard or support channel. This exists so that external refund is reflected here, not to
    trigger one."""
    payment = await payments_repo.get_by_id(session, payment_id)
    if payment is None:
        raise NotFoundError("Payment not found")
    if payment.status != "SUCCESS":
        raise ConflictError("Only a successfully completed payment can be marked as refunded")

    payment.status = "REFUNDED"
    await payments_repo.record_payment_event(
        session,
        payment_id=payment.id,
        event_type="STATE_CHANGED",
        raw_payload={"to_status": "REFUNDED", "reason": reason},
    )
    session.add(
        FinancialLedgerEntry(
            entry_type="REFUND_DEBIT",
            amount=payment.amount,
            currency=payment.currency,
            user_id=payment.user_id,
            payment_id=payment.id,
            reference_type=payment.purpose.lower(),
            reference_id=payment.purpose_ref_id,
            created_by=actor_id,
            created_at=datetime.now(UTC),
        )
    )
    await write_audit_log(
        session, action="payment.refund", actor_user_id=actor_id, target_type="payment",
        target_id=str(payment.id), metadata={"reason": reason},
    )
    await session.commit()
    return payment
