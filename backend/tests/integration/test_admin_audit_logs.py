"""Admin audit log — read-only view of the audit trail every other admin action already
writes to (auctions/service.py, users/service.py, payments/service.py all call
`write_audit_log`); only SUPER_ADMIN has AUDIT_VIEW by default (core/permissions.py)."""

from __future__ import annotations

from .helpers import auction_payload, auth_header, register_and_login, register_and_login_with_mfa


async def test_requires_audit_view_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/audit-logs", headers=auth_header(token))
    assert resp.status_code == 403

    # AUCTION_MANAGER has plenty of other permissions, but not AUDIT_VIEW — and doesn't
    # require MFA, so this cleanly isolates "wrong permission" from "MFA not verified".
    manager_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    resp2 = await client.get("/api/v1/admin/audit-logs", headers=auth_header(manager_token))
    assert resp2.status_code == 403


async def test_super_admin_can_list_and_filter_audit_logs(client):
    super_admin_token, _ = await register_and_login_with_mfa(client, role="SUPER_ADMIN")
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")

    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await auction_payload(), headers=auth_header(admin_token)
    )
    auction_id = create_resp.json()["id"]

    listing = await client.get(
        "/api/v1/admin/audit-logs",
        params={"action": "auction.create"},
        headers=auth_header(super_admin_token),
    )
    assert listing.status_code == 200, listing.text
    assert any(log["target_id"] == auction_id for log in listing.json()["items"])
    assert all(log["action"] == "auction.create" for log in listing.json()["items"])
