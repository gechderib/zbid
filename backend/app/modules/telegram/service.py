"""Telegram Mini App `initData` validation — docs/security.md §5.

This is the ONLY place `initData` is parsed/trusted. `initDataUnsafe` (the frontend's
convenience object) never reaches the backend and is never treated as authenticated identity
anywhere in this codebase — the frontend sends the raw signed string, and only the HMAC
check here decides whether its contents can be trusted.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import parse_qsl

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.modules.auth import service as auth_service
from app.modules.auth.rate_limit import enforce_rate_limit
from app.modules.auth.schemas import MfaRequiredResponse, TokenResponse
from app.modules.telegram.models import TelegramAccount
from app.modules.users import repository as users_repo
from app.modules.users.models import User

_WEBAPP_DATA_KEY = b"WebAppData"


@dataclass(frozen=True)
class TelegramIdentity:
    telegram_user_id: int
    username: str | None
    first_name: str | None
    last_name: str | None
    auth_date: int


def validate_init_data(
    init_data: str, *, bot_token: str, max_age_seconds: int
) -> TelegramIdentity:
    pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    data = dict(pairs)

    provided_hash = data.pop("hash", None)
    if not provided_hash:
        raise UnauthorizedError("Telegram initData is missing its signature")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))

    secret_key = hmac.new(_WEBAPP_DATA_KEY, bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed_hash, provided_hash):
        raise UnauthorizedError("Telegram initData signature is invalid")

    try:
        auth_date = int(data["auth_date"])
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Telegram initData is missing auth_date") from exc

    if time.time() - auth_date > max_age_seconds:
        raise UnauthorizedError("Telegram initData has expired; please reopen the Mini App")

    try:
        user_payload = json.loads(data["user"])
    except (KeyError, json.JSONDecodeError) as exc:
        raise UnauthorizedError("Telegram initData is missing user information") from exc

    return TelegramIdentity(
        telegram_user_id=int(user_payload["id"]),
        username=user_payload.get("username"),
        first_name=user_payload.get("first_name"),
        last_name=user_payload.get("last_name"),
        auth_date=auth_date,
    )


async def _get_telegram_account(
    session: AsyncSession, telegram_user_id: int
) -> TelegramAccount | None:
    stmt = select(TelegramAccount).where(TelegramAccount.telegram_user_id == telegram_user_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def _get_or_create_user_for_telegram(
    session: AsyncSession, identity: TelegramIdentity
) -> User:
    """Only ever creates a brand-new account, or logs into one Telegram already created.

    Linking a Telegram identity to a *pre-existing* email/phone account only ever happens via
    `link_telegram_account`, which requires an authenticated caller — this function never
    attaches a Telegram identity to an account it didn't create itself in this same flow,
    which is the concrete control against account-takeover-via-unverified-linking
    (docs/security.md §5).
    """
    now = datetime.now(UTC)
    account = await _get_telegram_account(session, identity.telegram_user_id)

    if account is not None:
        account.telegram_username = identity.username
        account.last_auth_at = now
        user = await users_repo.get_user_by_id(session, account.user_id)
        assert user is not None
        return user

    user = await users_repo.create_user(
        session,
        email=None,
        phone=None,
        password_hash=None,
        status="ACTIVE",
        display_name=identity.first_name or identity.username,
    )
    await session.flush()
    session.add(
        TelegramAccount(
            user_id=user.id,
            telegram_user_id=identity.telegram_user_id,
            telegram_username=identity.username,
            linked_at=now,
            last_auth_at=now,
        )
    )
    user = await users_repo.get_user_by_id(session, user.id)
    assert user is not None
    return user


async def login_or_register_via_telegram(
    session: AsyncSession,
    redis: Redis,
    *,
    settings: Settings,
    init_data: str,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[TokenResponse, str] | MfaRequiredResponse:
    identity = validate_init_data(
        init_data,
        bot_token=settings.telegram_bot_token,
        max_age_seconds=settings.telegram_init_data_max_age,
    )
    await enforce_rate_limit(
        redis,
        key=f"ratelimit:telegram_auth:{identity.telegram_user_id}",
        limit=settings.rate_limit_login_per_minute,
        window_seconds=60,
    )
    user = await _get_or_create_user_for_telegram(session, identity)
    role_names = users_repo.user_role_names(user)

    if auth_service.requires_mfa_for_roles(role_names) and user.mfa_enabled:
        mfa_token = auth_service.create_mfa_pending_token(user.id, settings=settings)
        await session.commit()
        return MfaRequiredResponse(mfa_token=mfa_token)

    mfa_verified = not auth_service.requires_mfa_for_roles(role_names)
    return await auth_service.issue_full_session(
        session,
        settings=settings,
        user=user,
        role_names=role_names,
        mfa_verified=mfa_verified,
        ip_address=ip_address,
        user_agent=user_agent,
    )


async def link_telegram_account(
    session: AsyncSession, user: User, *, settings: Settings, init_data: str
) -> None:
    """Links Telegram to an already-authenticated user's account. Never callable
    unauthenticated — the caller (router) must resolve `user` via a normal auth dependency
    first (docs/security.md §5)."""
    identity = validate_init_data(
        init_data,
        bot_token=settings.telegram_bot_token,
        max_age_seconds=settings.telegram_init_data_max_age,
    )

    existing_for_telegram_id = await _get_telegram_account(session, identity.telegram_user_id)
    if existing_for_telegram_id is not None:
        raise ConflictError("This Telegram account is already linked to a zbid account")

    existing_for_user = await session.execute(
        select(TelegramAccount).where(TelegramAccount.user_id == user.id)
    )
    if existing_for_user.scalar_one_or_none() is not None:
        raise ConflictError("Your account already has a linked Telegram identity")

    now = datetime.now(UTC)
    session.add(
        TelegramAccount(
            user_id=user.id,
            telegram_user_id=identity.telegram_user_id,
            telegram_username=identity.username,
            linked_at=now,
            last_auth_at=now,
        )
    )
    await session.commit()
