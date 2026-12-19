from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.auctions.models import Auction
from app.modules.bidding.models import Bid


async def list_active_bids_for_participant(
    session: AsyncSession, participant_id: uuid.UUID
) -> list[Bid]:
    """A participant has at most one ACTIVE bid when `allow_multiple_bids` is false, but can
    have several when it's true — always return the full list and let callers decide what
    "active" means for their check, rather than assuming a single row (which would raise on
    a multi-bid auction)."""
    stmt = select(Bid).where(Bid.participant_id == participant_id, Bid.status == "ACTIVE")
    return list((await session.execute(stmt)).scalars().all())


async def count_active_bids_for_participant(
    session: AsyncSession, participant_id: uuid.UUID
) -> int:
    return len(await list_active_bids_for_participant(session, participant_id))


async def list_my_bids(
    session: AsyncSession, participant_ids: list[uuid.UUID]
) -> list[tuple[Bid, Auction]]:
    """Returns each bid alongside its auction (with images and result loaded) — the My Bids
    page shows the prize photo, the countdown and, once settled, the outcome per draw."""
    if not participant_ids:
        return []
    stmt = (
        select(Bid, Auction)
        .join(Auction, Bid.auction_id == Auction.id)
        .options(selectinload(Auction.images), selectinload(Auction.result))
        .where(Bid.participant_id.in_(participant_ids))
        .order_by(Bid.submitted_at.desc())
    )
    return [(bid, auction) for bid, auction in (await session.execute(stmt)).all()]
