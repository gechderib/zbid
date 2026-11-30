from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auctions import repository as auctions_repo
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
    return [
        BidRead(
            id=bid.id,
            auction_id=bid.auction_id,
            auction_title=title,
            amount=bid.amount,
            status=bid.status,
            submitted_at=bid.submitted_at,
        )
        for bid, title in rows
    ]
