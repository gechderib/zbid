"""Bid placement — docs/auction-rules.md §4.

Every precondition is checked inside one service method, inside one DB transaction, in the
documented order. There is no public "submit a bid" entrypoint any more: every bid costs its
own service fee (docs/payment-flow.md §7), so `_place_bid` is only ever called from the
payment-confirmation path once that fee has actually been collected. The active-bid-count
invariant's real enforcement is the `SELECT ... FOR UPDATE` lock on the participant row taken
before it (not a DB unique index, which can only express "at most one").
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


def _decimal_places(value: Decimal) -> int:
    """Counts the decimal digits *as submitted* — unlike quantize-and-compare, this tells
    "4" (0 places) apart from "4.00" (2 places) even though they're numerically equal, which
    is what lets `_validate_amount` reject anything with MORE than the allowed decimal places."""
    exponent = value.as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0


def _validate_amount(amount: Decimal, snapshot: AuctionRuleSnapshot) -> Decimal:
    try:
        places = _decimal_places(amount)
    except (InvalidOperation, ValueError) as exc:
        raise ValidationAppError("Invalid bid amount") from exc

    # At most N decimal places — "4", "4.5" and "4.56" are all valid bids when precision is 2;
    # only something with MORE than N places (e.g. "4.567") is rejected. This is the
    # server-side backstop for any API caller, consistent with "never rely on frontend
    # validation," even though the frontend already caps what a user can type.
    if places > snapshot.bid_precision:
        raise ValidationAppError(
            f"Bid amount must have at most {snapshot.bid_precision} decimal place(s), "
            f"e.g. {quantize(snapshot.min_bid, snapshot.bid_precision)}"
        )
    if not (snapshot.min_bid <= amount <= snapshot.max_bid):
        raise ValidationAppError(
            f"Bid must be between {snapshot.min_bid} and {snapshot.max_bid}"
        )
    if not is_multiple_of_increment(amount, snapshot.min_bid, snapshot.bid_increment):
        raise ValidationAppError(
            f"Bid must be a multiple of {snapshot.bid_increment} starting from {snapshot.min_bid}"
        )
    return amount


async def _maybe_auto_extend(session: AsyncSession, auction: Auction, snapshot: AuctionRuleSnapshot) -> None:
    if snapshot.auto_extend_seconds <= 0:
        return
    now = datetime.now(UTC)
    trigger_window = auction.closes_at - timedelta(seconds=snapshot.auto_extend_seconds)
    if now >= trigger_window:
        auction.closes_at = auction.closes_at + timedelta(seconds=snapshot.auto_extend_seconds)


async def _place_bid(
    session: AsyncSession, *, auction_id: uuid.UUID, user_id: uuid.UUID, amount: Decimal
) -> None:
    """Places one bid, without committing — every bid is paid for before it exists (every
    submission costs its own service fee, docs/payment-flow.md §7), so the only caller is the
    payment-confirmation path (`modules/payments/service.py::_grant_bid_fee`), already
    mid-transaction; this lets it fold the bid into its own commit instead of nesting one.
    Every raise below happens before any flush, so a caller catching one of these never has to
    worry about an aborted sub-transaction — there's nothing uncommitted left to clean up."""
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "OPEN":
        raise ConflictError("This auction is not currently accepting bids")

    snapshot = auction.rule_snapshot
    if snapshot is None:
        raise ConflictError("This auction has no active rule configuration")

    # Locked for the rest of this transaction — this (not a DB unique index, which can't
    # express "at most N active bids") is what makes the active-bid-count check below race-free
    # against a second concurrent submission from the same participant (docs/auction-rules.md §4).
    participant = await auctions_repo.get_participant_for_update(session, auction_id, user_id)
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
        # The participant-row lock above is what actually prevents the active-bid-count race
        # now; this is just a defensive backstop against any other constraint violation, so it
        # never surfaces as a raw 500.
        raise ConflictError("Couldn't submit this bid — please try again") from exc

    session.add(
        BidHistory(
            bid_id=new_bid.id,
            previous_amount=previous_amount,
            new_amount=normalized_amount,
            action=history_action,
        )
    )

    await _maybe_auto_extend(session, auction, snapshot)

    await session.flush()
