"""Auction lifecycle use cases — docs/auction-rules.md.

Only the transitions documented in docs/auction-rules.md §1 are reachable through this
module; every other requested transition is rejected with a 409 (`InvalidStateTransitionError`)
and audited.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ConflictError, InvalidStateTransitionError, NotFoundError
from app.modules.admin.audit import write_audit_log
from app.modules.auctions import repository as auctions_repo
from app.modules.auctions.models import Auction, AuctionParticipant, AuctionRuleSnapshot
from app.modules.auctions.schemas import (
    AuctionCreateRequest,
    AuctionDetailRead,
    AuctionListItem,
    AuctionResultRead,
    JoinAuctionResponse,
    ParticipationStatus,
    RuleSnapshotRead,
)
from app.modules.bidding.repository import list_active_bids_for_participant
from app.modules.payments import service as payments_service
from app.modules.payments.provider import PaymentProvider
from app.modules.users.models import User

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slugify(title: str) -> str:
    base = _SLUG_RE.sub("-", title.lower()).strip("-") or "auction"
    return f"{base}-{uuid.uuid4().hex[:8]}"


async def create_auction(
    session: AsyncSession, data: AuctionCreateRequest, *, created_by: uuid.UUID
) -> Auction:
    auction = Auction(
        slug=_slugify(data.title),
        title=data.title,
        description=data.description,
        prize_estimated_value=data.prize_estimated_value,
        status="DRAFT",
        participation_fee=data.participation_fee,
        currency=data.currency.upper(),
        opens_at=data.opens_at,
        closes_at=data.closes_at,
        created_by=created_by,
    )
    session.add(auction)
    await session.flush()

    session.add(
        AuctionRuleSnapshot(
            auction_id=auction.id,
            min_bid=data.min_bid,
            max_bid=data.max_bid,
            bid_increment=data.bid_increment,
            bid_precision=data.bid_precision,
            max_bids_per_user=data.max_bids_per_user,
            allow_multiple_bids=data.allow_multiple_bids,
            allow_bid_edit=data.allow_bid_edit,
            allow_bid_cancel=data.allow_bid_cancel,
            auto_extend_seconds=data.auto_extend_seconds,
            no_winner_policy=data.no_winner_policy,
            tie_breaking_policy=data.tie_breaking_policy,
            fee_refundable_on_no_win=data.fee_refundable_on_no_win,
            winner_claim_deadline_hours=data.winner_claim_deadline_hours,
        )
    )
    await write_audit_log(
        session, action="auction.create", actor_user_id=created_by, target_type="auction",
        target_id=str(auction.id),
    )
    await session.commit()
    return auction


async def _transition(
    session: AsyncSession,
    auction_id: uuid.UUID,
    *,
    allowed_from: set[str],
    to_status: str,
    actor_id: uuid.UUID,
    action: str,
) -> Auction:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status not in allowed_from:
        raise InvalidStateTransitionError(
            f"Cannot move auction from {auction.status} to {to_status}"
        )
    auction.status = to_status
    await write_audit_log(
        session, action=action, actor_user_id=actor_id, target_type="auction",
        target_id=str(auction.id), metadata={"to_status": to_status},
    )
    await session.commit()
    return auction


async def publish_auction(session: AsyncSession, auction_id: uuid.UUID, *, actor_id: uuid.UUID) -> Auction:
    return await _transition(
        session, auction_id, allowed_from={"DRAFT"}, to_status="SCHEDULED",
        actor_id=actor_id, action="auction.publish",
    )


async def cancel_auction(session: AsyncSession, auction_id: uuid.UUID, *, actor_id: uuid.UUID) -> Auction:
    return await _transition(
        session, auction_id, allowed_from={"DRAFT", "SCHEDULED", "OPEN"}, to_status="CANCELLED",
        actor_id=actor_id, action="auction.cancel",
    )


async def postpone_auction(session: AsyncSession, auction_id: uuid.UUID, *, actor_id: uuid.UUID) -> Auction:
    return await _transition(
        session, auction_id, allowed_from={"SCHEDULED"}, to_status="POSTPONED",
        actor_id=actor_id, action="auction.postpone",
    )


async def reschedule_auction(
    session: AsyncSession,
    auction_id: uuid.UUID,
    *,
    opens_at: datetime,
    closes_at: datetime,
    actor_id: uuid.UUID,
) -> Auction:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "POSTPONED":
        raise InvalidStateTransitionError("Only a postponed auction can be rescheduled")
    if closes_at <= opens_at:
        raise ConflictError("closes_at must be after opens_at")
    auction.opens_at = opens_at
    auction.closes_at = closes_at
    auction.status = "SCHEDULED"
    await write_audit_log(
        session, action="auction.reschedule", actor_user_id=actor_id, target_type="auction",
        target_id=str(auction.id),
    )
    await session.commit()
    return auction


async def join_auction(
    session: AsyncSession,
    auction_id: uuid.UUID,
    *,
    user: User,
    provider: PaymentProvider,
) -> JoinAuctionResponse:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "OPEN":
        raise ConflictError("This auction is not open for participation")

    is_free = auction.participation_fee == Decimal("0")
    settings = get_settings()

    existing = await auctions_repo.get_participant(session, auction_id, user.id)
    if existing is not None:
        checkout_url = None
        if existing.status == "PENDING_PAYMENT":
            payment = await payments_service.initiate_participation_payment(
                session,
                user=user,
                auction=auction,
                provider=provider,
                settings=settings,
            )
            checkout_url = payment.checkout_url
        return JoinAuctionResponse(
            participant_id=existing.id,
            status=existing.status,
            payment_required=existing.status == "PENDING_PAYMENT",
            checkout_url=checkout_url,
        )

    participant = AuctionParticipant(
        auction_id=auction_id,
        user_id=user.id,
        status="ELIGIBLE" if is_free else "PENDING_PAYMENT",
    )
    session.add(participant)
    await session.commit()
    await session.refresh(participant)

    checkout_url = None
    if not is_free:
        payment = await payments_service.initiate_participation_payment(
            session,
            user=user,
            auction=auction,
            provider=provider,
            settings=settings,
        )
        checkout_url = payment.checkout_url

    return JoinAuctionResponse(
        participant_id=participant.id,
        status=participant.status,
        payment_required=not is_free,
        checkout_url=checkout_url,
    )


async def get_auction_detail(
    session: AsyncSession, auction_id: uuid.UUID, *, current_user_id: uuid.UUID | None
) -> AuctionDetailRead:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None or auction.status == "DRAFT":
        raise NotFoundError("Auction not found")

    participant_count = await auctions_repo.count_participants(session, auction_id)

    my_participation = ParticipationStatus(is_participant=False)
    if current_user_id is not None:
        participant = await auctions_repo.get_participant(session, auction_id, current_user_id)
        if participant is not None:
            active_bids = await list_active_bids_for_participant(session, participant.id)
            my_participation = ParticipationStatus(
                is_participant=True,
                status=participant.status,
                has_active_bid=len(active_bids) > 0,
            )

    return AuctionDetailRead(
        id=auction.id,
        slug=auction.slug,
        title=auction.title,
        status=auction.status,
        participation_fee=auction.participation_fee,
        currency=auction.currency,
        prize_estimated_value=auction.prize_estimated_value,
        opens_at=auction.opens_at,
        closes_at=auction.closes_at,
        description=auction.description,
        image_urls=[],
        rules=RuleSnapshotRead.model_validate(auction.rule_snapshot)
        if auction.rule_snapshot
        else None,
        participant_count=participant_count,
        my_participation=my_participation,
    )


async def list_public_auctions(
    session: AsyncSession, *, status: str | None, search: str | None, limit: int, offset: int
) -> list[AuctionListItem]:
    if status == "DRAFT":
        return []
    auctions = await auctions_repo.list_auctions(
        session, status=status, search=search, limit=limit, offset=offset
    )
    return [AuctionListItem.model_validate(a) for a in auctions if a.status != "DRAFT"]


async def get_auction_result(
    session: AsyncSession, auction_id: uuid.UUID, *, current_user_id: uuid.UUID | None
) -> AuctionResultRead:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None or auction.status == "DRAFT":
        raise NotFoundError("Auction not found")
    if auction.status != "COMPLETED":
        raise ConflictError("This auction has not been settled yet")

    result = await auctions_repo.get_result(session, auction_id)
    if result is None:
        raise ConflictError("This auction has not been settled yet")

    i_am_winner = False
    if current_user_id is not None and result.winning_bid_id is not None:
        participant = await auctions_repo.get_participant(session, auction_id, current_user_id)
        if participant is not None:
            active_bids = await list_active_bids_for_participant(session, participant.id)
            i_am_winner = any(b.id == result.winning_bid_id for b in active_bids)

    return AuctionResultRead(
        policy_applied=result.policy_applied,
        winning_amount=result.winning_amount,
        qualifying_bid_count=result.qualifying_bid_count,
        total_bid_count=result.total_bid_count,
        settled_at=result.settled_at,
        i_am_the_winner=i_am_winner,
    )
