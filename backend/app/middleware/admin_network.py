"""Application-level admin network restriction — Layer 2 of docs/security.md §4.

This is a FastAPI dependency, applied to every admin router (not global middleware), so it
composes cleanly with auth dependencies and is trivially testable in isolation. It is a
companion to the Nginx-level allowlist (Layer 1), never a replacement for it — see
docs/security.md for why both layers are required.
"""

from __future__ import annotations

import ipaddress

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError
from app.db.session import get_db_session
from app.modules.admin.audit import write_audit_log


def resolve_client_ip(request: Request, settings: Settings) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    """Resolve the real client IP, trusting forwarded headers only from trusted proxies.

    Brief rule: never trust arbitrary X-Forwarded-For values from public clients. If the
    immediate TCP peer is not one of our own trusted reverse proxies, forwarded headers are
    ignored entirely and the raw socket peer address is used instead — a request that
    reaches this process directly (bypassing Nginx) cannot spoof its way past the allowlist
    by setting its own X-Forwarded-For.
    """
    peer_host = request.client.host if request.client else None
    if peer_host is None:
        raise ForbiddenError("Unable to determine client address", error_code="ADMIN_NETWORK_DENIED")

    peer_ip = ipaddress.ip_address(peer_host)

    peer_is_trusted_proxy = any(
        peer_ip in network for network in settings.trusted_proxy_networks
    )

    if not peer_is_trusted_proxy:
        return peer_ip

    forwarded_for = request.headers.get("x-forwarded-for")
    if not forwarded_for:
        # Trusted proxy didn't forward an origin IP — treat the proxy's own IP as the
        # client, which will almost certainly fail the allowlist check (correct: fail closed).
        return peer_ip

    # Leftmost entry is the original client in a standard X-Forwarded-For chain, but only
    # trustworthy because we already confirmed the immediate peer is our own proxy.
    first_hop = forwarded_for.split(",")[0].strip()
    return ipaddress.ip_address(first_hop)


def _is_allowed(
    ip: ipaddress.IPv4Address | ipaddress.IPv6Address, settings: Settings
) -> bool:
    return any(ip in network for network in settings.admin_allowed_networks)


async def require_admin_network(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    settings = get_settings()

    if not settings.admin_access_restriction_enabled:
        return

    try:
        client_ip = resolve_client_ip(request, settings)
        allowed = _is_allowed(client_ip, settings)
    except ValueError:
        # Malformed/unparseable address: fail closed per docs/security.md §4.
        allowed = False
        client_ip = None

    if not allowed:
        await write_audit_log(
            session,
            action="admin.access_denied",
            ip_address=str(client_ip) if client_ip else None,
            metadata={"path": request.url.path},
        )
        await session.commit()
        raise ForbiddenError(
            "Admin access is not permitted from this network", error_code="ADMIN_NETWORK_DENIED"
        )
