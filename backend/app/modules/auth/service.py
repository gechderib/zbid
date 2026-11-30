"""Authentication use cases: register, login (+ MFA challenge), refresh, logout.

See docs/security.md §1. Each public method here owns its transaction (commits on success,
and lets exceptions propagate so the session rolls back) — callers (routers) never issue
their own commit.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pyotp
from redis.asyncio import Redis
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.permissions import MFA_REQUIRED_ROLES, ROLE_PERMISSIONS
from app.modules.admin.audit import write_audit_log
from app.modules.auth import security
from app.modules.auth.rate_limit import enforce_rate_limit
from app.modules.auth.schemas import (
    MfaEnrollResponse,
    MfaRequiredResponse,
    RegisterRequest,
    TokenResponse,
)
from app.modules.users import repository as users_repo
from app.modules.users.models import User, UserSession
from app.modules.users.schemas import UserRead

_MFA_PENDING_TYPE = "mfa_pending"
_MFA_PENDING_TTL_SECONDS = 300
_MAX_MFA_ATTEMPTS_PER_WINDOW = 5
_MFA_ATTEMPT_WINDOW_SECONDS = 300


def permissions_for_roles(role_names: list[str]) -> list[str]:
    seen: set[str] = set()
    for role in role_names:
        seen.update(ROLE_PERMISSIONS.get(role, []))
    return sorted(seen)


def requires_mfa_for_roles(role_names: list[str]) -> bool:
    return bool(MFA_REQUIRED_ROLES.intersection(role_names))


async def register(session: AsyncSession, data: RegisterRequest) -> UserRead:
    if data.email and await users_repo.get_user_by_email(session, data.email):
        raise ConflictError("An account with this email already exists")
    if data.phone and await users_repo.get_user_by_phone(session, data.phone):
        raise ConflictError("An account with this phone number already exists")

    user = await users_repo.create_user(
        session,
        email=data.email,
        phone=data.phone,
        password_hash=security.hash_password(data.password),
        status="PENDING_VERIFICATION",
        display_name=data.display_name,
    )
    await session.commit()
    reloaded = await users_repo.get_user_by_id(session, user.id)
    assert reloaded is not None
    user = reloaded
    return UserRead(
        id=user.id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        has_password=user.password_hash is not None,
        roles=users_repo.user_role_names(user),
    )


async def issue_full_session(
    session: AsyncSession,
    *,
    settings: Settings,
    user: User,
    role_names: list[str],
    mfa_verified: bool,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[TokenResponse, str]:
    """Returns (response_body, raw_refresh_token). The raw token is never part of the
    response body's schema — the router sets it as an HttpOnly cookie and nothing else ever
    sees it in plaintext again (docs/security.md §1)."""
    refresh_token = security.generate_refresh_token()
    now = datetime.now(UTC)
    session.add(
        UserSession(
            user_id=user.id,
            refresh_token_hash=security.hash_refresh_token(refresh_token),
            issued_at=now,
            expires_at=now + timedelta(days=settings.refresh_token_expire_days),
            user_agent=user_agent,
            ip_address=ip_address,
            mfa_verified=mfa_verified,
        )
    )
    access_token = security.create_access_token(
        settings=settings,
        user_id=user.id,
        roles=role_names,
        permissions=permissions_for_roles(role_names),
        mfa_verified=mfa_verified,
    )
    await session.commit()

    response = TokenResponse(
        access_token=access_token,
        user=UserRead(
            id=user.id,
            email=user.email,
            phone=user.phone,
            status=user.status,
            mfa_enabled=user.mfa_enabled,
            has_password=user.password_hash is not None,
            roles=role_names,
        ),
    )
    return response, refresh_token


async def login(
    session: AsyncSession,
    redis: Redis,
    *,
    settings: Settings,
    email: str | None,
    phone: str | None,
    password: str,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[TokenResponse, str] | MfaRequiredResponse:
    identifier = (email or phone or "").lower()
    await enforce_rate_limit(
        redis,
        key=f"ratelimit:login:ip:{ip_address}",
        limit=settings.rate_limit_login_per_minute,
        window_seconds=60,
    )
    await enforce_rate_limit(
        redis,
        key=f"ratelimit:login:account:{identifier}",
        limit=settings.rate_limit_login_per_minute,
        window_seconds=60,
    )

    user = (
        await users_repo.get_user_by_email(session, email)
        if email
        else await users_repo.get_user_by_phone(session, phone or "")
    )

    if user is None or user.password_hash is None or not security.verify_password(
        user.password_hash, password
    ):
        await write_audit_log(
            session,
            action="auth.login_failed",
            ip_address=ip_address,
            metadata={"identifier": identifier},
        )
        await session.commit()
        raise UnauthorizedError("Invalid credentials")

    if user.status == "SUSPENDED":
        raise ForbiddenError("This account has been suspended")

    if security.password_needs_rehash(user.password_hash):
        user.password_hash = security.hash_password(password)

    role_names = users_repo.user_role_names(user)

    if requires_mfa_for_roles(role_names) and user.mfa_enabled:
        mfa_token = create_mfa_pending_token(user.id, settings=settings)
        await session.commit()
        return MfaRequiredResponse(mfa_token=mfa_token)

    mfa_verified = not requires_mfa_for_roles(role_names)
    return await issue_full_session(
        session,
        settings=settings,
        user=user,
        role_names=role_names,
        mfa_verified=mfa_verified,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def create_mfa_pending_token(user_id: uuid.UUID, *, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "typ": _MFA_PENDING_TYPE,
        "iat": now,
        "exp": now + timedelta(seconds=_MFA_PENDING_TTL_SECONDS),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=security.JWT_ALGORITHM)


def _decode_mfa_pending_token(token: str, *, settings: Settings) -> uuid.UUID:
    try:
        payload: dict[str, Any] = jwt.decode(
            token, settings.secret_key, algorithms=[security.JWT_ALGORITHM]
        )
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired MFA challenge") from exc

    if payload.get("typ") != _MFA_PENDING_TYPE:
        raise UnauthorizedError("Invalid MFA challenge token")
    return uuid.UUID(payload["sub"])


async def verify_mfa_and_login(
    session: AsyncSession,
    redis: Redis,
    *,
    settings: Settings,
    mfa_token: str,
    code: str,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[TokenResponse, str]:
    user_id = _decode_mfa_pending_token(mfa_token, settings=settings)

    await enforce_rate_limit(
        redis,
        key=f"ratelimit:mfa:{user_id}",
        limit=_MAX_MFA_ATTEMPTS_PER_WINDOW,
        window_seconds=_MFA_ATTEMPT_WINDOW_SECONDS,
    )

    user = await users_repo.get_user_by_id(session, user_id)
    if user is None or not user.mfa_enabled or not user.totp_secret_encrypted:
        raise UnauthorizedError("MFA is not configured for this account")

    secret = security.decrypt_secret(user.totp_secret_encrypted, settings=settings)
    if not pyotp.TOTP(secret).verify(code, valid_window=1):
        await write_audit_log(session, action="auth.mfa_failed", actor_user_id=user.id)
        await session.commit()
        raise UnauthorizedError("Invalid authentication code")

    role_names = users_repo.user_role_names(user)
    return await issue_full_session(
        session,
        settings=settings,
        user=user,
        role_names=role_names,
        mfa_verified=True,
        ip_address=ip_address,
        user_agent=user_agent,
    )


async def enroll_mfa(session: AsyncSession, user: User, *, settings: Settings) -> MfaEnrollResponse:
    secret = pyotp.random_base32()
    user.totp_secret_encrypted = security.encrypt_secret(secret, settings=settings)
    await session.commit()

    issuer = settings.mfa_issuer_name
    account_name = user.email or user.phone or str(user.id)
    uri = pyotp.TOTP(secret).provisioning_uri(name=account_name, issuer_name=issuer)
    return MfaEnrollResponse(secret=secret, provisioning_uri=uri)


async def enable_mfa(
    session: AsyncSession,
    user: User,
    *,
    code: str,
    settings: Settings,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[TokenResponse, str]:
    if not user.totp_secret_encrypted:
        raise ConflictError("Call /auth/mfa/enroll first")

    secret = security.decrypt_secret(user.totp_secret_encrypted, settings=settings)
    if not pyotp.TOTP(secret).verify(code, valid_window=1):
        raise UnauthorizedError("Invalid authentication code")

    user.mfa_enabled = True

    # Any session issued before MFA was enabled carries `mfa_verified=False` and must not
    # keep working forever via refresh — revoke them now that MFA is mandatory for this
    # account's roles.
    await session.execute(
        update(UserSession)
        .where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
            UserSession.mfa_verified.is_(False),
        )
        .values(revoked_at=datetime.now(UTC))
    )

    role_names = users_repo.user_role_names(user)
    return await issue_full_session(
        session,
        settings=settings,
        user=user,
        role_names=role_names,
        mfa_verified=True,
        ip_address=ip_address,
        user_agent=user_agent,
    )


async def refresh_session(
    session: AsyncSession, *, settings: Settings, raw_refresh_token: str
) -> tuple[str, str]:
    """Rotates the refresh token and returns (new_access_token, new_raw_refresh_token).

    Reuse of an already-rotated (revoked) refresh token revokes every session for that user
    and fails the request — classic refresh-token-theft detection (docs/security.md §1).
    """
    token_hash = security.hash_refresh_token(raw_refresh_token)
    stmt = select(UserSession).where(UserSession.refresh_token_hash == token_hash)
    existing = (await session.execute(stmt)).scalar_one_or_none()

    if existing is None:
        raise UnauthorizedError("Invalid refresh token")

    if existing.revoked_at is not None:
        await session.execute(
            update(UserSession)
            .where(UserSession.user_id == existing.user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        await write_audit_log(
            session,
            action="auth.refresh_token_reuse_detected",
            actor_user_id=existing.user_id,
        )
        await session.commit()
        raise UnauthorizedError("Refresh token has already been used; all sessions revoked")

    if existing.expires_at < datetime.now(UTC):
        raise UnauthorizedError("Refresh token expired")

    user = await users_repo.get_user_by_id(session, existing.user_id)
    if user is None or user.status == "SUSPENDED":
        raise UnauthorizedError("Account is not active")

    existing.revoked_at = datetime.now(UTC)

    new_raw_token = security.generate_refresh_token()
    session.add(
        UserSession(
            user_id=user.id,
            refresh_token_hash=security.hash_refresh_token(new_raw_token),
            issued_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
            user_agent=existing.user_agent,
            ip_address=existing.ip_address,
            mfa_verified=existing.mfa_verified,
        )
    )

    role_names = users_repo.user_role_names(user)
    # Propagated from the session being rotated, not recomputed — the session row is the
    # durable record of whether MFA was actually satisfied when it was created.
    mfa_verified = existing.mfa_verified
    access_token = security.create_access_token(
        settings=settings,
        user_id=user.id,
        roles=role_names,
        permissions=permissions_for_roles(role_names),
        mfa_verified=mfa_verified,
    )
    await session.commit()
    return access_token, new_raw_token


async def logout(session: AsyncSession, *, raw_refresh_token: str) -> None:
    token_hash = security.hash_refresh_token(raw_refresh_token)
    stmt = select(UserSession).where(UserSession.refresh_token_hash == token_hash)
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing is not None and existing.revoked_at is None:
        existing.revoked_at = datetime.now(UTC)
        await session.commit()
