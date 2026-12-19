"""Auction lifecycle use cases — docs/auction-rules.md.

Only the transitions documented in docs/auction-rules.md §1 are reachable through this
module; every other requested transition is rejected with a 409 (`InvalidStateTransitionError`)
and audited.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictError,
    ForbiddenError,
    InvalidStateTransitionError,
    NotFoundError,
)
from app.modules.admin.audit import write_audit_log
from app.modules.auctions import repository as auctions_repo
from app.modules.auctions.models import Auction, AuctionRuleSnapshot
from app.modules.auctions.schemas import (
    AdminAuctionDetailRead,
    AdminAuctionListItem,
    AdminAuctionListResponse,
    AdminAuctionResultRead,
    AdminBidRead,
    AdminParticipantRead,
    AuctionCreateRequest,
    AuctionDetailRead,
    AuctionListItem,
    AuctionResultRead,
    BidBatchRequest,
    BidBatchResponse,
    ClaimPaymentResponse,
    ParticipationStatus,
    RuleSnapshotRead,
)
from app.modules.bidding import service as bidding_service
from app.modules.bidding.repository import (
    count_active_bids_for_participant,
    list_active_bids_for_participant,
)
from app.modules.payments import repository as payments_repo
from app.modules.payments import service as payments_service
from app.modules.payments.provider import PaymentProvider
from app.modules.settings import service as settings_service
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


async def submit_bid_batch(
    session: AsyncSession,
    auction_id: uuid.UUID,
    *,
    user: User,
    provider: PaymentProvider,
    data: BidBatchRequest,
) -> BidBatchResponse:
    """Every bid costs its own service fee — there is no free bid, and no separate "join"
    step before you can bid. Paying for N amounts here places N bids once that payment is
    confirmed (`payments/service.py::_grant_bid_fee`), never before.
    """
    max_batch = await settings_service.get_max_bids_per_batch(session)
    if len(data.amounts) > max_batch:
        raise ConflictError(f"You can submit at most {max_batch} bid(s) in one batch")

    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "OPEN":
        raise ConflictError("This draw is not open for bidding")
    if auction.rule_snapshot is None:
        raise ConflictError("This draw has no active rule configuration")

    snapshot = auction.rule_snapshot
    for amount in data.amounts:
        bidding_service._validate_amount(amount, snapshot)

    # Fail fast, before any money changes hands: a batch that would blow past the per-person
    # cap (or add a second bid to a single-bid auction) must never be charged for in the first
    # place — the alternative is a paid-for bid silently never materializing at grant time.
    existing_participant = await auctions_repo.get_participant(session, auction_id, user.id)
    active_bid_count = 0
    if existing_participant is not None:
        active_bid_count = await count_active_bids_for_participant(session, existing_participant.id)
    effective_max = snapshot.max_bids_per_user if snapshot.allow_multiple_bids else 1
    if active_bid_count + len(data.amounts) > effective_max:
        remaining = max(effective_max - active_bid_count, 0)
        raise ConflictError(
            f"You can place at most {remaining} more bid(s) on this draw "
            f"(limit {effective_max} per person)"
        )

    settings = get_settings()
    if data.payment_method is not None:
        assert data.phone is not None  # enforced by BidBatchRequest's own validator
        payment = await payments_service.initiate_bid_fee_direct_charge(
            session,
            user=user,
            auction=auction,
            amounts=data.amounts,
            payment_method=data.payment_method,
            customer_phone=data.phone,
            provider=provider,
            settings=settings,
        )
    else:
        payment = await payments_service.initiate_bid_fee_payment(
            session,
            user=user,
            auction=auction,
            amounts=data.amounts,
            provider=provider,
            settings=settings,
        )
    # When this resumed an earlier, still-payable attempt instead of charging again, reflect
    # *that* payment's actual bid count/total — not the (never charged) amounts just submitted.
    bid_count = len(payment.pending_bid_amounts) if payment.pending_bid_amounts else len(data.amounts)
    return BidBatchResponse(
        bid_count=bid_count,
        service_fee=auction.participation_fee,
        total_amount=payment.amount,
        currency=payment.currency,
        internal_reference=payment.internal_reference,
        checkout_url=payment.checkout_url,
        direct_charge_auth_type=payment.direct_charge_auth_type,
    )


async def claim_prize(
    session: AsyncSession, auction_id: uuid.UUID, *, user: User, provider: PaymentProvider
) -> ClaimPaymentResponse:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")
    if auction.status != "COMPLETED":
        raise ConflictError("This draw has not been settled yet")

    result = await auctions_repo.get_result(session, auction_id)
    if result is None or result.winning_bid_id is None:
        raise ConflictError("This draw has no winner to claim")

    participant = await auctions_repo.get_participant(session, auction_id, user.id)
    if participant is None:
        raise ForbiddenError("You did not win this draw")
    active_bids = await list_active_bids_for_participant(session, participant.id)
    if not any(b.id == result.winning_bid_id for b in active_bids):
        raise ForbiddenError("You did not win this draw")

    payment = await payments_service.initiate_claim_payment(
        session, user=user, auction=auction, result=result, provider=provider, settings=get_settings()
    )
    assert payment.checkout_url is not None
    return ClaimPaymentResponse(
        checkout_url=payment.checkout_url,
        amount=payment.amount,
        currency=payment.currency,
        expires_at=payment.expires_at,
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
            active_bid_count = await count_active_bids_for_participant(session, participant.id)
            my_participation = ParticipationStatus(
                is_participant=True,
                active_bid_count=active_bid_count,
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
        image_urls=image_urls_for(auction),
        rules=RuleSnapshotRead.model_validate(auction.rule_snapshot)
        if auction.rule_snapshot
        else None,
        participant_count=participant_count,
        my_participation=my_participation,
    )


def image_url_for(storage_key: str) -> str:
    """`storage_key` is either an absolute URL or a site path ("/prizes/bike.jpg") served by
    the frontend's static files; both are returned as-is. A bare key gets a leading slash."""
    if storage_key.startswith(("http://", "https://", "/")):
        return storage_key
    return f"/{storage_key}"


def image_urls_for(auction: Auction) -> list[str]:
    return [image_url_for(img.storage_key) for img in sorted(auction.images, key=lambda i: i.position)]


async def list_public_auctions(
    session: AsyncSession, *, status: str | None, search: str | None, limit: int, offset: int
) -> list[AuctionListItem]:
    if status == "DRAFT":
        return []
    auctions = await auctions_repo.list_auctions(
        session, status=status, search=search, limit=limit, offset=offset
    )
    visible = [a for a in auctions if a.status != "DRAFT"]

    completed_ids = [a.id for a in visible if a.status == "COMPLETED"]
    results_by_auction = await auctions_repo.get_results_for_auctions(session, completed_ids)

    bid_counts = await auctions_repo.count_active_bids(session, [a.id for a in visible])

    items = []
    for auction in visible:
        item = AuctionListItem.model_validate(auction)
        item.bid_count = bid_counts.get(auction.id, 0)
        urls = image_urls_for(auction)
        item.image_url = urls[0] if urls else None
        result = results_by_auction.get(auction.id)
        item.winning_amount = result.winning_amount if result else None
        items.append(item)
    return items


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
    claim_payment_status: str | None = None
    claim_deadline: datetime | None = None
    if current_user_id is not None and result.winning_bid_id is not None:
        participant = await auctions_repo.get_participant(session, auction_id, current_user_id)
        if participant is not None:
            active_bids = await list_active_bids_for_participant(session, participant.id)
            i_am_winner = any(b.id == result.winning_bid_id for b in active_bids)
        if i_am_winner:
            claim_payment = await payments_repo.get_by_purpose_ref(
                session, user_id=current_user_id, purpose="PRIZE_CLAIM", purpose_ref_id=str(auction_id)
            )
            if claim_payment is not None:
                claim_payment_status = claim_payment.status
                claim_deadline = claim_payment.expires_at

    return AuctionResultRead(
        policy_applied=result.policy_applied,
        winning_amount=result.winning_amount,
        qualifying_bid_count=result.qualifying_bid_count,
        total_bid_count=result.total_bid_count,
        settled_at=result.settled_at,
        i_am_the_winner=i_am_winner,
        claim_payment_status=claim_payment_status,
        claim_deadline=claim_deadline,
    )


# ---- Admin ----


async def list_admin_auctions(
    session: AsyncSession, *, status: str | None, search: str | None, limit: int, offset: int
) -> AdminAuctionListResponse:
    """Unlike the public listing, this includes DRAFT auctions — an admin needs to see
    everything that exists, not just what's published."""
    rows, total = await auctions_repo.list_admin_auctions(
        session, status=status, search=search, limit=limit, offset=offset
    )
    items = [
        AdminAuctionListItem(
            id=auction.id,
            slug=auction.slug,
            title=auction.title,
            status=auction.status,
            participation_fee=auction.participation_fee,
            currency=auction.currency,
            opens_at=auction.opens_at,
            closes_at=auction.closes_at,
            created_at=auction.created_at,
            participant_count=count,
        )
        for auction, count in rows
    ]
    return AdminAuctionListResponse(items=items, total=total)


async def get_admin_auction_detail(
    session: AsyncSession, auction_id: uuid.UUID
) -> AdminAuctionDetailRead:
    auction = await auctions_repo.get_by_id(session, auction_id)
    if auction is None:
        raise NotFoundError("Auction not found")

    participant_rows = await auctions_repo.list_participants_with_bids(session, auction_id)
    participants = [
        AdminParticipantRead(
            user_id=user.id,
            phone=user.phone,
            email=user.email,
            status=participant.status,
            joined_at=participant.joined_at,
            bids=[AdminBidRead.model_validate(bid) for bid in bids],
        )
        for participant, user, bids in participant_rows
    ]

    result = await auctions_repo.get_result(session, auction_id)

    return AdminAuctionDetailRead(
        id=auction.id,
        slug=auction.slug,
        title=auction.title,
        description=auction.description,
        status=auction.status,
        participation_fee=auction.participation_fee,
        currency=auction.currency,
        prize_estimated_value=auction.prize_estimated_value,
        opens_at=auction.opens_at,
        closes_at=auction.closes_at,
        created_at=auction.created_at,
        rules=RuleSnapshotRead.model_validate(auction.rule_snapshot)
        if auction.rule_snapshot
        else None,
        result=AdminAuctionResultRead.model_validate(result) if result else None,
        participants=participants,
    )
