from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.redis import get_redis
from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.router import client_ip, set_refresh_cookie
from app.modules.auth.schemas import MfaRequiredResponse, TelegramAuthRequest, TokenResponse
from app.modules.telegram import service
from app.modules.users.models import User

auth_router = APIRouter(prefix="/auth", tags=["telegram"])
me_router = APIRouter(prefix="/me", tags=["telegram"])


@auth_router.post("/telegram", response_model=TokenResponse | MfaRequiredResponse)
async def telegram_login(
    data: TelegramAuthRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse | MfaRequiredResponse:
    result = await service.login_or_register_via_telegram(
        session,
        get_redis(),
        settings=settings,
        init_data=data.init_data,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    if isinstance(result, MfaRequiredResponse):
        return result

    token_response, raw_refresh_token = result
    set_refresh_cookie(response, raw_refresh_token, settings=settings)
    return token_response


@me_router.post("/telegram/link", status_code=204, response_model=None)
async def link_telegram(
    data: TelegramAuthRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> None:
    await service.link_telegram_account(session, user, settings=settings, init_data=data.init_data)
