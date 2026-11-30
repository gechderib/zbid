"""Scheduled auction open/close + settlement — docs/auction-rules.md §1, §5.

Runs on the sync session (app/workers/db.py), never the async request-path session — see
docs/architecture.md §3. The backend, not a browser countdown, is what actually opens and
closes auctions.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.logging import get_logger
from app.domain.auction_settlement import (
    BidCandidate,
    NoWinnerPolicy,
    SettlementRules,
    TieBreakingPolicy,
    settle,
)
from app.domain.money import quantize
from app.modules.auctions.models import (
    Auction,
    AuctionParticipant,
    AuctionResult,
    AuctionRuleSnapshot,
)
from app.modules.bidding.models import Bid
from app.modules.notifications.models import Notification
from app.modules.payments.models import Payment
from app.modules.payments.service import _generate_internal_reference
from app.workers.celery_app import celery_app
from app.workers.db import worker_session

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.auction_lifecycle.open_due_auctions")  # type: ignore[misc]
def open_due_auctions() -> int:
    now = datetime.now(UTC)
    with worker_session() as session:
        due = session.execute(
            select(Auction).where(Auction.status == "SCHEDULED", Auction.opens_at <= now)
        ).scalars().all()
        for auction in due:
            auction.status = "OPEN"
        count = len(due)
    if count:
        logger.info("auctions.opened", count=count)
    return count


@celery_app.task(name="app.workers.tasks.auction_lifecycle.close_due_auctions")  # type: ignore[misc]
def close_due_auctions() -> int:
    now = datetime.now(UTC)
    with worker_session() as session:
        due = session.execute(
            select(Auction).where(Auction.status == "OPEN", Auction.closes_at <= now)
        ).scalars().all()
        auction_ids = [str(a.id) for a in due]
        for auction in due:
            auction.status = "CLOSING"

    for auction_id in auction_ids:
        settle_auction.delay(auction_id)

    if auction_ids:
        logger.info("auctions.closing", count=len(auction_ids))
    return len(auction_ids)


@celery_app.task(  # type: ignore[misc]
    name="app.workers.tasks.auction_lifecycle.settle_auction",
    autoretry_for=(Exception,),
    max_retries=5,
    retry_backoff=True,
)
def settle_auction(auction_id_str: str) -> None:
    """Idempotent by construction: the unique constraint on `auction_results.auction_id`
    (docs/database.md) means a second concurrent/retried run can never produce a second
    result row — this function checks for that row first and exits if found, inside the same
    row-locked transaction, so there is no window for a duplicate."""
    auction_id = uuid.UUID(auction_id_str)

    with worker_session() as session:
        auction = session.execute(
            select(Auction).where(Auction.id == auction_id).with_for_update()
        ).scalar_one_or_none()
        if auction is None:
            logger.warning("settle_auction.auction_not_found", auction_id=auction_id_str)
            return

        existing_result = session.execute(
            select(AuctionResult).where(AuctionResult.auction_id == auction_id)
        ).scalar_one_or_none()
        if existing_result is not None:
            if auction.status != "COMPLETED":
                auction.status = "COMPLETED"
            logger.info("settle_auction.already_settled", auction_id=auction_id_str)
            return

        if auction.status not in ("OPEN", "CLOSING"):
            logger.warning(
                "settle_auction.unexpected_status",
                auction_id=auction_id_str,
                status=auction.status,
            )
            return

        snapshot = session.execute(
            select(AuctionRuleSnapshot).where(AuctionRuleSnapshot.auction_id == auction_id)
        ).scalar_one()

        bid_rows = session.execute(
            select(Bid, AuctionParticipant.user_id)
            .join(AuctionParticipant, Bid.participant_id == AuctionParticipant.id)
            .where(
                Bid.auction_id == auction_id,
                Bid.status == "ACTIVE",
                AuctionParticipant.status == "ELIGIBLE",
            )
        ).all()

        candidates = [
            BidCandidate(bid_id=str(bid.id), amount=bid.amount, submitted_at=bid.submitted_at)
            for bid, _user_id in bid_rows
        ]
        bid_id_to_user_id = {str(bid.id): user_id for bid, user_id in bid_rows}

        rules = SettlementRules(
            no_winner_policy=NoWinnerPolicy(snapshot.no_winner_policy),
            tie_breaking_policy=TieBreakingPolicy(snapshot.tie_breaking_policy),
        )
        settled_at = datetime.now(UTC)
        outcome = settle(candidates, rules, tie_break_seed=f"{auction_id}|{settled_at.isoformat()}")

        winner_user_id = (
            bid_id_to_user_id.get(outcome.winning_bid_id) if outcome.winning_bid_id else None
        )

        session.add(
            AuctionResult(
                auction_id=auction_id,
                winning_bid_id=uuid.UUID(outcome.winning_bid_id)
                if outcome.winning_bid_id
                else None,
                winning_amount=outcome.winning_amount,
                qualifying_bid_count=outcome.qualifying_bid_count,
                total_bid_count=outcome.total_bid_count,
                policy_applied=outcome.policy_applied,
                settled_at=settled_at,
            )
        )
        auction.status = "COMPLETED"

        # The winner's payment for their own winning bid amount — created unpaid, with no
        # Chapa checkout yet (that's generated lazily, on demand, when they actually go to pay:
        # `modules/payments/service.py::initiate_claim_payment`), since the claim window can be
        # days long and a checkout session shouldn't sit around unused anywhere near that.
        if winner_user_id is not None and outcome.winning_amount is not None:
            session.add(
                Payment(
                    user_id=winner_user_id,
                    purpose="PRIZE_CLAIM",
                    purpose_ref_id=str(auction_id),
                    # Chapa (and `payments.amount`'s own column scale) only support 2 decimal
                    # places for an actual charge — a bid can carry up to 4 for the uniqueness
                    # game mechanic itself (`bid_precision`), so round the real money owed
                    # explicitly here rather than leaving it to the column's own truncation.
                    amount=quantize(outcome.winning_amount, 2),
                    currency=auction.currency,
                    status="CREATED",
                    internal_reference=_generate_internal_reference(),
                    expires_at=settled_at
                    + timedelta(hours=snapshot.winner_claim_deadline_hours),
                )
            )

        eligible_user_ids = session.execute(
            select(AuctionParticipant.user_id).where(
                AuctionParticipant.auction_id == auction_id,
                AuctionParticipant.status == "ELIGIBLE",
            )
        ).scalars().all()
        for user_id in eligible_user_ids:
            session.add(
                Notification(
                    user_id=user_id,
                    type="auction_result",
                    payload={
                        "auction_id": str(auction_id),
                        "auction_title": auction.title,
                        "won": user_id == winner_user_id,
                        "winning_amount": str(outcome.winning_amount)
                        if outcome.winning_amount is not None
                        else None,
                        "policy_applied": outcome.policy_applied,
                    },
                )
            )

        logger.info(
            "auction.settled",
            auction_id=auction_id_str,
            policy_applied=outcome.policy_applied,
            has_winner=outcome.winning_bid_id is not None,
        )
