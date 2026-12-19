from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auctions import repository as auctions_repo
from app.modules.auctions import service as auctions_service
from app.modules.auth.dependencies import get_current_user
from app.modules.bidding import repository as bidding_repo
from app.modules.bidding.schemas import BidRead
from app.modules.users.models import User

# There is no POST .../bids endpoint any more — every bid costs its own service fee, so bids
# are only ever placed via the payment-gated batch endpoint (modules/auctions/router.py
# `POST /auctions/{id}/bids/batch`). This router now only reads bids back.
my_bids_router = APIRouter(prefix="/me/bids", tags=["bidding"])


@my_bids_router.get("", response_model=list[BidRead])
async def list_my_bids(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[BidRead]:
    participants = await auctions_repo.get_participants_for_user(session, user.id)
    rows = await bidding_repo.list_my_bids(session, [p.id for p in participants])
    bid_counts = await auctions_repo.count_active_bids(
        session, list({auction.id for _, auction in rows})
    )
    out: list[BidRead] = []
    for bid, auction in rows:
        urls = auctions_service.image_urls_for(auction)
        result = auction.result
        out.append(
            BidRead(
                id=bid.id,
                auction_id=bid.auction_id,
                auction_title=auction.title,
                amount=bid.amount,
                status=bid.status,
                submitted_at=bid.submitted_at,
                auction_status=auction.status,
                auction_closes_at=auction.closes_at,
                currency=auction.currency,
                auction_image_url=urls[0] if urls else None,
                auction_bid_count=bid_counts.get(auction.id, 0),
                winning_amount=result.winning_amount if result else None,
                is_winning=bool(result and result.winning_bid_id == bid.id),
            )
        )
    return out
