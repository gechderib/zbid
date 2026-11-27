from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auctions import repository as auctions_repo
from app.modules.auth.dependencies import get_current_user
from app.modules.bidding import repository as bidding_repo
from app.modules.bidding import service
from app.modules.bidding.schemas import BidCreateRequest, BidRead
from app.modules.users.models import User

auction_bids_router = APIRouter(prefix="/auctions", tags=["bidding"])
my_bids_router = APIRouter(prefix="/me/bids", tags=["bidding"])


@auction_bids_router.post("/{auction_id}/bids", response_model=BidRead, status_code=201)
async def submit_bid(
    auction_id: uuid.UUID,
    data: BidCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> BidRead:
    return await service.submit_bid(
        session, auction_id=auction_id, user_id=user.id, amount=data.amount
    )


@my_bids_router.get("", response_model=list[BidRead])
async def list_my_bids(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[BidRead]:
    participants = await auctions_repo.get_participants_for_user(session, user.id)
    bids = await bidding_repo.list_my_bids(session, [p.id for p in participants])
    return [BidRead.model_validate(b) for b in bids]
