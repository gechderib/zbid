"""FastAPI auth dependencies: resolve the caller, then gate by permission (+ MFA where
required). Every protected endpoint depends on `Depends(require_permission(...))` or, for
endpoints that only need *a* logged-in user (profile, MFA enrollment), on
`get_current_principal`/`get_current_user` directly — never on a frontend-only check
(docs/security.md §2).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import MFA_REQUIRED_ROLES
from app.db.session import get_db_session
from app.modules.auth.security import decode_access_token
from app.modules.users.models import User
from app.modules.users.repository import get_user_by_id

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentPrincipal:
    user_id: uuid.UUID
    roles: list[str]
    permissions: list[str]
    mfa_verified: bool


async def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> CurrentPrincipal:
    if credentials is None:
        raise UnauthorizedError("Missing credentials")

    settings = get_settings()
    try:
        payload = decode_access_token(credentials.credentials, settings=settings)
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired token") from exc

    return CurrentPrincipal(
        user_id=uuid.UUID(payload["sub"]),
        roles=payload.get("roles", []),
        permissions=payload.get("permissions", []),
        mfa_verified=payload.get("mfa_verified", False),
    )


async def get_current_user(
    principal: CurrentPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    user = await get_user_by_id(session, principal.user_id)
    if user is None or user.status in ("SUSPENDED", "DELETED"):
        raise UnauthorizedError("Account is not active")
    return user


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_db_session),
) -> User | None:
    """For endpoints that are public but personalize their response when the caller happens
    to be logged in (e.g. an auction detail page showing "your" participation status) — never
    use this where authentication is actually required; it silently returns None instead of
    rejecting a missing/invalid token.
    """
    if credentials is None:
        return None
    try:
        principal = await get_current_principal(credentials)
    except UnauthorizedError:
        return None
    return await get_user_by_id(session, principal.user_id)


def require_permission(
    permission: str,
) -> Callable[[CurrentPrincipal], Awaitable[CurrentPrincipal]]:
    """Builds a dependency that authorizes `permission` for the current principal.

    A privileged role whose token has `mfa_verified=False` (not yet enrolled, or minted from
    a pre-MFA session) is rejected here, not merely warned about in the UI — this is the
    concrete backend enforcement docs/security.md §1 and §3 describe.
    """

    async def _dependency(
        principal: CurrentPrincipal = Depends(get_current_principal),
    ) -> CurrentPrincipal:
        if permission not in principal.permissions:
            raise ForbiddenError(f"Missing required permission: {permission}")

        if MFA_REQUIRED_ROLES.intersection(principal.roles) and not principal.mfa_verified:
            raise ForbiddenError(
                "This account's role requires MFA verification before this action is allowed"
            )

        return principal

    return _dependency
