"""Shared-secret gate on every `/admin/*` request — applied once, at `include_router(...,
dependencies=[...])` in app/api/v1/router.py, not repeated per endpoint.

This is one more layer on top of the normal JWT + permission + MFA checks
(auth/dependencies.py::require_permission), never a replacement for them: a leaked/guessed
access token still can't do anything without this header, and a leaked key still can't do
anything without a valid, permissioned session. Honest limitation worth knowing: the admin
*frontend* has to know this value to keep working, so unlike SECRET_KEY it is not secret from
anyone who inspects that bundle — its real value is filtering out traffic that never went
through the real frontend at all (scanners, stray bots, accidental exposure), not stopping a
determined attacker who already has the admin UI's JS.
"""

from __future__ import annotations

import hmac

from fastapi import Header

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

_HEADER_NAME = "X-Admin-Api-Key"


async def require_admin_api_key(
    x_admin_api_key: str | None = Header(default=None, alias=_HEADER_NAME),
) -> None:
    settings = get_settings()

    if not settings.admin_api_key:
        # Fail closed: an unconfigured key must never mean "skip this check", or deploying
        # without setting ADMIN_API_KEY would silently leave every admin route unprotected by
        # this layer.
        raise UnauthorizedError("Admin API key is not configured on the server")

    if not x_admin_api_key or not hmac.compare_digest(x_admin_api_key, settings.admin_api_key):
        raise UnauthorizedError("Missing or invalid admin API key")
