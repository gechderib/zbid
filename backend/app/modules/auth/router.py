"""POST /api/v1/auth/*. See docs/security.md §1 for the cookie/CSRF design this implements."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError
from app.core.redis import get_redis
from app.db.session import get_db_session
from app.modules.auth import service
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.schemas import (
    LoginRequest,
    MfaEnableRequest,
    MfaEnrollResponse,
    MfaRequiredResponse,
    MfaVerifyRequest,
    RefreshResponse,
    RegisterRequest,
    TokenResponse,
)
from app.modules.users.models import User
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

_REFRESH_COOKIE_NAME = "zbid_refresh_token"
_REFRESH_COOKIE_PATH = "/api/v1/auth"


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def set_refresh_cookie(response: Response, token: str, *, settings: Settings) -> None:
    response.set_cookie(
        key=_REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_expire_days * 24 * 3600,
        path=_REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.is_production,
        samesite="strict",
    )


def _require_csrf_header(request: Request) -> None:
    # The one cookie-authenticated endpoint (refresh) additionally requires this header,
    # which a cross-site form submission cannot set — docs/security.md §1.
    if request.headers.get("x-requested-with") != "XMLHttpRequest":
        raise ForbiddenError("Missing CSRF protection header")


@router.post("/register", response_model=UserRead, status_code=201)
async def register(
    data: RegisterRequest, session: AsyncSession = Depends(get_db_session)
) -> UserRead:
    return await service.register(session, data)


@router.post("/login", response_model=TokenResponse | MfaRequiredResponse)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse | MfaRequiredResponse:
    result = await service.login(
        session,
        get_redis(),
        settings=settings,
        email=data.email,
        phone=data.phone,
        password=data.password,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    if isinstance(result, MfaRequiredResponse):
        return result

    token_response, raw_refresh_token = result
    set_refresh_cookie(response, raw_refresh_token, settings=settings)
    return token_response


@router.post("/mfa/verify", response_model=TokenResponse)
async def verify_mfa(
    data: MfaVerifyRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    token_response, raw_refresh_token = await service.verify_mfa_and_login(
        session,
        get_redis(),
        settings=settings,
        mfa_token=data.mfa_token,
        code=data.code,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    set_refresh_cookie(response, raw_refresh_token, settings=settings)
    return token_response


@router.post("/mfa/enroll", response_model=MfaEnrollResponse)
async def enroll_mfa(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> MfaEnrollResponse:
    return await service.enroll_mfa(session, user, settings=settings)


@router.post("/mfa/enable", response_model=TokenResponse)
async def enable_mfa(
    data: MfaEnableRequest,
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    token_response, raw_refresh_token = await service.enable_mfa(
        session,
        user,
        code=data.code,
        settings=settings,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    set_refresh_cookie(response, raw_refresh_token, settings=settings)
    return token_response


@router.post("/refresh", response_model=RefreshResponse)
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> RefreshResponse:
    _require_csrf_header(request)
    raw_token = request.cookies.get(_REFRESH_COOKIE_NAME)
    if not raw_token:
        raise ForbiddenError("Missing refresh token")

    access_token, new_raw_token = await service.refresh_session(
        session, settings=settings, raw_refresh_token=raw_token
    )
    set_refresh_cookie(response, new_raw_token, settings=settings)
    return RefreshResponse(access_token=access_token)


@router.post("/logout", status_code=204, response_model=None)
async def logout(
    request: Request, response: Response, session: AsyncSession = Depends(get_db_session)
) -> None:
    raw_token = request.cookies.get(_REFRESH_COOKIE_NAME)
    if raw_token:
        await service.logout(session, raw_refresh_token=raw_token)
    response.delete_cookie(_REFRESH_COOKIE_NAME, path=_REFRESH_COOKIE_PATH)
