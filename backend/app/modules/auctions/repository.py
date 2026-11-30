from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.auctions.models import (
    Auction,
    AuctionParticipant,
    AuctionResult,
    AuctionRuleSnapshot,
)


async def get_by_id(session: AsyncSession, auction_id: uuid.UUID) -> Auction | None:
    stmt = (
        select(Auction)
        .where(Auction.id == auction_id)
        .options(selectinload(Auction.rule_snapshot), selectinload(Auction.images))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_by_slug(session: AsyncSession, slug: str) -> Auction | None:
    stmt = (
        select(Auction)
        .where(Auction.slug == slug)
        .options(selectinload(Auction.rule_snapshot), selectinload(Auction.images))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def list_auctions(
    session: AsyncSession,
    *,
    status: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> list[Auction]:
    stmt = select(Auction).order_by(Auction.opens_at.desc()).limit(limit).offset(offset)
    if status:
        stmt = stmt.where(Auction.status == status)
    if search:
        stmt = stmt.where(Auction.title.ilike(f"%{search}%"))
    return list((await session.execute(stmt)).scalars().all())


async def count_participants(session: AsyncSession, auction_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(AuctionParticipant).where(
        AuctionParticipant.auction_id == auction_id, AuctionParticipant.status == "ELIGIBLE"
    )
    return (await session.execute(stmt)).scalar_one()


async def get_participant(
    session: AsyncSession, auction_id: uuid.UUID, user_id: uuid.UUID
) -> AuctionParticipant | None:
    stmt = select(AuctionParticipant).where(
        AuctionParticipant.auction_id == auction_id, AuctionParticipant.user_id == user_id
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_participant_for_update(
    session: AsyncSession, auction_id: uuid.UUID, user_id: uuid.UUID
) -> AuctionParticipant | None:
    """Locks the participant row for the duration of the transaction — the real concurrency
    guard for the active-bid-count check (docs/auction-rules.md §4): two concurrent bid
    submissions from the same participant now serialize on this lock instead of racing to
    insert, which a DB-level unique index can no longer do once more than one simultaneous
    active bid is allowed (`allow_multiple_bids = true`)."""
    stmt = (
        select(AuctionParticipant)
        .where(AuctionParticipant.auction_id == auction_id, AuctionParticipant.user_id == user_id)
        .with_for_update()
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_participants_for_user(
    session: AsyncSession, user_id: uuid.UUID
) -> list[AuctionParticipant]:
    stmt = select(AuctionParticipant).where(AuctionParticipant.user_id == user_id)
    return list((await session.execute(stmt)).scalars().all())


async def get_result(session: AsyncSession, auction_id: uuid.UUID) -> AuctionResult | None:
    stmt = select(AuctionResult).where(AuctionResult.auction_id == auction_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_results_for_auctions(
    session: AsyncSession, auction_ids: list[uuid.UUID]
) -> dict[uuid.UUID, AuctionResult]:
    if not auction_ids:
        return {}
    stmt = select(AuctionResult).where(AuctionResult.auction_id.in_(auction_ids))
    results = (await session.execute(stmt)).scalars().all()
    return {r.auction_id: r for r in results}


async def get_due_to_open(session: AsyncSession, *, now: datetime) -> list[Auction]:
    stmt = select(Auction).where(Auction.status == "SCHEDULED", Auction.opens_at <= now)
    return list((await session.execute(stmt)).scalars().all())


async def get_due_to_close(session: AsyncSession, *, now: datetime) -> list[Auction]:
    stmt = select(Auction).where(Auction.status == "OPEN", Auction.closes_at <= now)
    return list((await session.execute(stmt)).scalars().all())


async def get_rule_snapshot(
    session: AsyncSession, auction_id: uuid.UUID
) -> AuctionRuleSnapshot | None:
    stmt = select(AuctionRuleSnapshot).where(AuctionRuleSnapshot.auction_id == auction_id)
    return (await session.execute(stmt)).scalar_one_or_none()
