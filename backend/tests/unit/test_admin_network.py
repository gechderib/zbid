"""Tests the core IP-spoofing defense in the admin network restriction (Layer 2 of
docs/security.md §4): forwarded headers are trusted only from a confirmed trusted proxy.
"""

from __future__ import annotations

from starlette.requests import Request

from app.core.config import Settings
from app.middleware.admin_network import _is_allowed, resolve_client_ip


def _make_request(*, client_host: str, headers: dict[str, str]) -> Request:
    raw_headers = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    scope = {
        "type": "http",
        "client": (client_host, 12345),
        "headers": raw_headers,
    }
    return Request(scope)


def _settings(*, trusted_proxy_cidrs: str, admin_allowed_cidrs: str) -> Settings:
    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql+asyncpg://u:p@localhost/db",
        DATABASE_URL_SYNC="postgresql+psycopg://u:p@localhost/db",
        TRUSTED_PROXY_CIDRS=trusted_proxy_cidrs,
        ADMIN_ALLOWED_CIDRS=admin_allowed_cidrs,
    )  # type: ignore[call-arg, arg-type]


def test_untrusted_peer_cannot_spoof_forwarded_for():
    """A request hitting the backend directly (bypassing Nginx) must not be able to claim an
    allowlisted IP via X-Forwarded-For — the whole point of the trusted-proxy check."""
    settings = _settings(trusted_proxy_cidrs="172.16.0.0/12", admin_allowed_cidrs="10.10.0.0/16")
    request = _make_request(
        client_host="203.0.113.50",  # not a trusted proxy
        headers={"x-forwarded-for": "10.10.1.1"},  # attacker-supplied, claims to be allowlisted
    )

    resolved = resolve_client_ip(request, settings)

    assert str(resolved) == "203.0.113.50"  # real peer, header ignored
    assert not _is_allowed(resolved, settings)


def test_trusted_proxy_forwarded_for_is_honored():
    settings = _settings(trusted_proxy_cidrs="172.16.0.0/12", admin_allowed_cidrs="10.10.0.0/16")
    request = _make_request(
        client_host="172.18.0.2",  # our own Nginx, inside the trusted proxy CIDR
        headers={"x-forwarded-for": "10.10.1.1"},
    )

    resolved = resolve_client_ip(request, settings)

    assert str(resolved) == "10.10.1.1"
    assert _is_allowed(resolved, settings)


def test_trusted_proxy_with_multi_hop_forwarded_for_uses_leftmost():
    settings = _settings(trusted_proxy_cidrs="172.16.0.0/12", admin_allowed_cidrs="10.10.0.0/16")
    request = _make_request(
        client_host="172.18.0.2",
        headers={"x-forwarded-for": "10.10.1.1, 172.18.0.2"},
    )

    resolved = resolve_client_ip(request, settings)
    assert str(resolved) == "10.10.1.1"


def test_trusted_proxy_without_forwarded_header_fails_closed():
    settings = _settings(trusted_proxy_cidrs="172.16.0.0/12", admin_allowed_cidrs="10.10.0.0/16")
    request = _make_request(client_host="172.18.0.2", headers={})

    resolved = resolve_client_ip(request, settings)

    # Falls back to the proxy's own address, which is not in the admin allowlist.
    assert str(resolved) == "172.18.0.2"
    assert not _is_allowed(resolved, settings)


def test_ipv6_addresses_are_parsed_and_checked():
    settings = _settings(trusted_proxy_cidrs="::1/128", admin_allowed_cidrs="2001:db8::/32")
    request = _make_request(
        client_host="::1",
        headers={"x-forwarded-for": "2001:db8::1"},
    )

    resolved = resolve_client_ip(request, settings)
    assert _is_allowed(resolved, settings)
