"""Payment reconciliation + stale-payment cleanup — docs/payment-flow.md §7.

Uses the shared `app.domain.payment_verification.decide` so this sync path can never
disagree with the async request-path service about what a verification result means.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.domain.money import quantize
from app.domain.payment_verification import decide
from app.integrations.chapa.client import ChapaApiError, ChapaClient, from_chapa_minor_units
from app.modules.auctions.models import Auction, AuctionParticipant, AuctionRuleSnapshot
from app.modules.bidding.models import Bid, BidHistory
from app.modules.bidding.service import _validate_amount
from app.modules.payments.models import FinancialLedgerEntry, Payment, PaymentEvent
from app.workers.celery_app import celery_app
from app.workers.db import worker_session

logger = get_logger(__name__)

_RECONCILE_MIN_AGE_MINUTES = 2


@celery_app.task(  # type: ignore[misc]
    name="app.workers.tasks.payment_reconciliation.reconcile_pending_payments"
)
def reconcile_pending_payments() -> int:
    settings = get_settings()
    client = ChapaClient(base_url=settings.chapa_api_base_url, private_key=settings.chapa_private_key)
    cutoff = datetime.now(UTC) - timedelta(minutes=_RECONCILE_MIN_AGE_MINUTES)
    reconciled = 0

    with worker_session() as session:
        pending = session.execute(
            select(Payment).where(
                Payment.status.in_(["PENDING", "PROCESSING"]), Payment.initiated_at <= cutoff
            )
        ).scalars().all()

        for payment in pending:
            try:
                result = client.verify_transaction_sync(payment.internal_reference)
            except ChapaApiError as exc:
                logger.warning(
                    "reconciliation.verify_failed",
                    payment_id=str(payment.id),
                    error=str(exc),
                )
                continue

            outcome = decide(
                current_status=payment.status,
                payment_amount=payment.amount,
                payment_currency=payment.currency,
                payment_internal_reference=payment.internal_reference,
                provider_is_successful=result.status == "SUCCESS",
                provider_status=result.status,
                provider_amount=from_chapa_minor_units(
                    result.amount_minor_units, result.currency or payment.currency
                ),
                provider_currency=result.currency or payment.currency,
                provider_merchant_reference=result.merchant_reference,
            )

            if outcome.event_type != "NO_CHANGE":
                session.add(
                    PaymentEvent(
                        payment_id=payment.id,
                        event_type=f"RECONCILE_{outcome.event_type}",
                        raw_payload={"to_status": outcome.new_status},
                    )
                )
                reconciled += 1

            if outcome.new_status != payment.status:
                payment.status = outcome.new_status
                if outcome.new_status in ("SUCCESS", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"):
                    payment.completed_at = datetime.now(UTC)

            if outcome.grant_participation:
                if payment.purpose == "BID_FEE":
                    _grant_bid_fee_sync(session, payment)
                elif payment.purpose == "PRIZE_CLAIM":
                    _grant_claim_sync(session, payment)

    if reconciled:
        logger.info("reconciliation.completed", payments_updated=reconciled)
    return reconciled


def _place_bid_sync(session: Session, *, auction: Auction, user_id: uuid.UUID, amount: Decimal) -> None:
    """Sync mirror of `modules/bidding/service.py::_place_bid` — this worker runs on the sync
    session (app/workers/db.py) and can't await the async version, so the logic is duplicated
    here deliberately. Keep the two in sync if the bid-placement rules ever change. Silently
    skips (rather than raising) on any precondition failure — the payment is confirmed either
    way, since the money has genuinely been collected; a skipped bid just means one less entry
    for this batch, same as the async path's per-amount try/except."""
    if auction.status != "OPEN":
        return
    snapshot = session.execute(
        select(AuctionRuleSnapshot).where(AuctionRuleSnapshot.auction_id == auction.id)
    ).scalar_one_or_none()
    if snapshot is None:
        return

    participant = session.execute(
        select(AuctionParticipant)
        .where(AuctionParticipant.auction_id == auction.id, AuctionParticipant.user_id == user_id)
        .with_for_update()
    ).scalar_one_or_none()
    if participant is None or participant.status != "ELIGIBLE":
        return

    try:
        normalized_amount = _validate_amount(amount, snapshot)
    except Exception:
        return

    active_bids = session.execute(
        select(Bid).where(Bid.participant_id == participant.id, Bid.status == "ACTIVE")
    ).scalars().all()

    previous_amount = None
    history_action = "CREATED"
    if not snapshot.allow_multiple_bids:
        if active_bids:
            if not snapshot.allow_bid_edit:
                return
            active_bids[0].status = "SUPERSEDED"
            previous_amount = active_bids[0].amount
            history_action = "EDITED"
    elif len(active_bids) >= snapshot.max_bids_per_user:
        return

    new_bid = Bid(auction_id=auction.id, participant_id=participant.id, amount=normalized_amount)
    session.add(new_bid)
    try:
        session.flush()
    except IntegrityError:
        return
    session.add(
        BidHistory(
            bid_id=new_bid.id,
            previous_amount=previous_amount,
            new_amount=normalized_amount,
            action=history_action,
        )
    )


def _grant_bid_fee_sync(session: Session, payment: Payment) -> None:
    assert payment.purpose_ref_id is not None
    auction_id = uuid.UUID(payment.purpose_ref_id)
    participant = session.execute(
        select(AuctionParticipant)
        .where(
            AuctionParticipant.auction_id == auction_id,
            AuctionParticipant.user_id == payment.user_id,
        )
        .with_for_update()
    ).scalar_one_or_none()

    if participant is None:
        participant = AuctionParticipant(
            auction_id=auction_id, user_id=payment.user_id, status="ELIGIBLE", payment_id=payment.id
        )
        session.add(participant)
        session.flush()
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
        )
    )

    pending_amounts = payment.pending_bid_amounts or []
    payment.pending_bid_amounts = None
    auction = session.execute(
        select(Auction).where(Auction.id == auction_id)
    ).scalar_one_or_none()
    if auction is not None:
        snapshot = session.execute(
            select(AuctionRuleSnapshot).where(AuctionRuleSnapshot.auction_id == auction_id)
        ).scalar_one_or_none()
        for raw_amount in pending_amounts:
            amount = Decimal(raw_amount)
            if snapshot is not None:
                amount = quantize(amount, snapshot.bid_precision)
            _place_bid_sync(session, auction=auction, user_id=payment.user_id, amount=amount)


def _grant_claim_sync(session: Session, payment: Payment) -> None:
    session.add(
        FinancialLedgerEntry(
            entry_type="PRIZE_CLAIM_PAYMENT_CREDIT",
            amount=payment.amount,
            currency=payment.currency,
            user_id=payment.user_id,
            payment_id=payment.id,
            reference_type="auctions",
            reference_id=payment.purpose_ref_id,
        )
    )


@celery_app.task(  # type: ignore[misc]
    name="app.workers.tasks.payment_reconciliation.expire_stale_payments"
)
def expire_stale_payments() -> int:
    now = datetime.now(UTC)
    with worker_session() as session:
        stale = session.execute(
            select(Payment).where(
                Payment.status.in_(["CREATED", "PENDING", "PROCESSING"]), Payment.expires_at <= now
            )
        ).scalars().all()
        for payment in stale:
            payment.status = "EXPIRED"
            payment.completed_at = now
            session.add(
                PaymentEvent(
                    payment_id=payment.id,
                    event_type="STATE_CHANGED",
                    raw_payload={"to_status": "EXPIRED"},
                )
            )
        count = len(stale)

    if count:
        logger.info("payments.expired", count=count)
    return count
