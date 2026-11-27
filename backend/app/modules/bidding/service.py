"""Bid submission — docs/auction-rules.md §4.

Every precondition is checked inside one service method, inside one DB transaction, in the
documented order. The single-active-bid invariant's real enforcement is the partial unique
index on `bids` (docs/database.md) — the check here exists only to return a clean 409
instead of surfacing a raw constraint violation as a 500.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationAppError
from app.domain.money import is_multiple_of_increment, quantize
from app.modules.auctions import repository as auctions_repo
from app.modules.auctions.models import Auction, AuctionRuleSnapshot
from app.modules.bidding import repository as bidding_repo
from app.modules.bidding.models import Bid, BidHistory
from app.modules.bidding.schemas import BidRead


def _validate_amount(amount: Decimal, snapshot: AuctionRuleSnapshot) -> Decimal:
    try:
        normalized = quantize(amount, snapshot.bid_precision)
    except InvalidOperation as exc:
        raise ValidationAppError("Invalid bid amount") from exc

    if normalized != amount:
        raise ValidationAppError(
            f"Bid amount must have at most {snapshot.bid_precision} decimal places"
        )
    if not (snapshot.min_bid <= normalized <= snapshot.max_bid):
        raise ValidationAppError(
            f"Bid must be between {snapshot.min_bid} and {snapshot.max_bid}"
        )
    if not is_multiple_of_increment(normalized, snapshot.min_bid, snapshot.bid_increment):
        raise ValidationAppError(
            f"Bid must be a multiple of {snapshot.bid_increment} starting from {snapshot.min_bid}"
        )
    return normalized


async def _maybe_auto_extend(session: AsyncSession, auction: Auction, snapshot: AuctionRuleSnapshot) -> None:
    if snapshot.auto_extend_seconds <= 0:
        return
    now = datetime.now(UTC)
    trigger_window = auction.closes_at - timedelta(seconds=snapshot.auto_extend_seconds)
    if now >= trigger_window:
        auction.closes_at = auction.closes_at + timedelta(seconds=snapshot.auto_extend_seconds)


async def submit_bid(
    session: AsyncSession, *, auction_id: uuid.UUID, user_id: uuid.UUID, amount: Decimal
) -> BidRead:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "OPEN":
        raise ConflictError("This auction is not currently accepting bids")

    snapshot = auction.rule_snapshot
    if snapshot is None:
        raise ConflictError("This auction has no active rule configuration")

    participant = await auctions_repo.get_participant(session, auction_id, user_id)
    if participant is None or participant.status != "ELIGIBLE":
        raise ForbiddenError(
            "You must join this auction and complete any required payment before bidding"
        )

    normalized_amount = _validate_amount(amount, snapshot)

    active_bids = await bidding_repo.list_active_bids_for_participant(session, participant.id)
    previous_amount: Decimal | None = None
    history_action = "CREATED"

    if not snapshot.allow_multiple_bids:
        if active_bids:
            existing_active = active_bids[0]
            if not snapshot.allow_bid_edit:
                raise ConflictError("You already have an active bid on this auction")
            existing_active.status = "SUPERSEDED"
            previous_amount = existing_active.amount
            history_action = "EDITED"
    else:
        if len(active_bids) >= snapshot.max_bids_per_user:
            raise ConflictError(
                f"You may have at most {snapshot.max_bids_per_user} active bids on this auction"
            )

    new_bid = Bid(auction_id=auction_id, participant_id=participant.id, amount=normalized_amount)
    session.add(new_bid)

    try:
        await session.flush()
    except IntegrityError as exc:
        # Partial unique index caught a race the above check missed — translate to a clean
        # 409 rather than letting a raw constraint violation become a 500.
        raise ConflictError("You already have an active bid on this auction") from exc

    session.add(
        BidHistory(
            bid_id=new_bid.id,
            previous_amount=previous_amount,
            new_amount=normalized_amount,
            action=history_action,
        )
    )

    await _maybe_auto_extend(session, auction, snapshot)

    await session.commit()
    await session.refresh(new_bid)
    return BidRead.model_validate(new_bid)
