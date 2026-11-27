from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AUCTION_CANCEL, AUCTION_CREATE, AUCTION_PUBLISH, AUCTION_UPDATE
from app.db.session import get_db_session
from app.modules.auctions import service
from app.modules.auctions.schemas import (
    AuctionCreateRequest,
    AuctionDetailRead,
    AuctionListItem,
    AuctionResultRead,
    JoinAuctionResponse,
)
from app.modules.auth.dependencies import (
    CurrentPrincipal,
    get_current_user,
    get_current_user_optional,
    require_permission,
)
from app.modules.payments.dependencies import get_payment_provider
from app.modules.payments.provider import PaymentProvider
from app.modules.users.models import User

router = APIRouter(prefix="/auctions", tags=["auctions"])
admin_router = APIRouter(prefix="/admin/auctions", tags=["admin-auctions"])


@router.get("", response_model=list[AuctionListItem])
async def list_auctions(
    session: AsyncSession = Depends(get_db_session),
    status: str | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[AuctionListItem]:
    capped_limit = min(limit, 100)
    return await service.list_public_auctions(
        session, status=status, search=search, limit=capped_limit, offset=offset
    )


@router.get("/{auction_id}", response_model=AuctionDetailRead)
async def get_auction(
    auction_id: uuid.UUID,
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_db_session),
) -> AuctionDetailRead:
    return await service.get_auction_detail(
        session, auction_id, current_user_id=user.id if user else None
    )


@router.get("/{auction_id}/results", response_model=AuctionResultRead)
async def get_auction_results(
    auction_id: uuid.UUID,
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_db_session),
) -> AuctionResultRead:
    return await service.get_auction_result(
        session, auction_id, current_user_id=user.id if user else None
    )


@router.post("/{auction_id}/join", response_model=JoinAuctionResponse)
async def join_auction(
    auction_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    provider: PaymentProvider = Depends(get_payment_provider),
) -> JoinAuctionResponse:
    return await service.join_auction(session, auction_id, user=user, provider=provider)


# ---- Admin (require_permission enforces RBAC + MFA — docs/security.md §3) ----


@admin_router.post("", status_code=201)
async def create_auction(
    data: AuctionCreateRequest,
    principal: CurrentPrincipal = Depends(require_permission(AUCTION_CREATE)),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    auction = await service.create_auction(session, data, created_by=principal.user_id)
    return {"id": str(auction.id), "slug": auction.slug}


@admin_router.post("/{auction_id}/publish", status_code=204, response_model=None)
async def publish_auction(
    auction_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(AUCTION_PUBLISH)),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await service.publish_auction(session, auction_id, actor_id=principal.user_id)


@admin_router.post("/{auction_id}/cancel", status_code=204, response_model=None)
async def cancel_auction(
    auction_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(AUCTION_CANCEL)),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await service.cancel_auction(session, auction_id, actor_id=principal.user_id)


@admin_router.post("/{auction_id}/postpone", status_code=204, response_model=None)
async def postpone_auction(
    auction_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(AUCTION_UPDATE)),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await service.postpone_auction(session, auction_id, actor_id=principal.user_id)


class RescheduleRequest(BaseModel):
    opens_at: datetime
    closes_at: datetime


@admin_router.post("/{auction_id}/reschedule", status_code=204, response_model=None)
async def reschedule_auction(
    auction_id: uuid.UUID,
    data: RescheduleRequest,
    principal: CurrentPrincipal = Depends(require_permission(AUCTION_UPDATE)),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await service.reschedule_auction(
        session,
        auction_id,
        opens_at=data.opens_at,
        closes_at=data.closes_at,
        actor_id=principal.user_id,
    )
