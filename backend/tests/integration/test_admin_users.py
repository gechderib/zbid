"""Admin user management — list/search, suspend/reactivate, and role grant/revoke. Suspend
actually blocks login (auth/service.py), not just a status label."""

from __future__ import annotations

from .helpers import auth_header, register_and_login, register_and_login_with_mfa


async def test_admin_list_requires_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/users", headers=auth_header(token))
    assert resp.status_code == 403


async def test_admin_can_list_and_search_users(client):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")
    _, target_id = await register_and_login(client)

    listing = await client.get("/api/v1/admin/users", headers=auth_header(admin_token))
    assert listing.status_code == 200, listing.text
    assert any(u["id"] == str(target_id) for u in listing.json()["items"])

    detail = await client.get(f"/api/v1/admin/users/{target_id}", headers=auth_header(admin_token))
    assert detail.status_code == 200, detail.text
    assert detail.json()["roles"] == ["CUSTOMER"]


async def test_suspend_blocks_login_and_reactivate_restores_it(client):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")
    target_email = f"suspend-test-{__import__('uuid').uuid4().hex[:8]}@example.com"
    register_resp = await client.post(
        "/api/v1/auth/register", json={"email": target_email, "password": "pin123"}
    )
    target_id = register_resp.json()["id"]

    suspend_resp = await client.post(
        f"/api/v1/admin/users/{target_id}/suspend", headers=auth_header(admin_token)
    )
    assert suspend_resp.status_code == 200, suspend_resp.text
    assert suspend_resp.json()["status"] == "SUSPENDED"

    blocked_login = await client.post(
        "/api/v1/auth/login", json={"email": target_email, "password": "pin123"}
    )
    assert blocked_login.status_code == 403

    reactivate_resp = await client.post(
        f"/api/v1/admin/users/{target_id}/reactivate", headers=auth_header(admin_token)
    )
    assert reactivate_resp.status_code == 200
    assert reactivate_resp.json()["status"] == "ACTIVE"

    restored_login = await client.post(
        "/api/v1/auth/login", json={"email": target_email, "password": "pin123"}
    )
    assert restored_login.status_code == 200


async def test_cannot_suspend_own_account(client):
    admin_token, admin_id = await register_and_login_with_mfa(client, role="ADMIN")
    resp = await client.post(
        f"/api/v1/admin/users/{admin_id}/suspend", headers=auth_header(admin_token)
    )
    assert resp.status_code == 409


async def test_assign_and_remove_a_role(client):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")
    _, target_id = await register_and_login(client)

    grant_resp = await client.post(
        f"/api/v1/admin/users/{target_id}/roles",
        json={"role": "AUCTION_MANAGER"},
        headers=auth_header(admin_token),
    )
    assert grant_resp.status_code == 200, grant_resp.text
    assert set(grant_resp.json()["roles"]) == {"CUSTOMER", "AUCTION_MANAGER"}

    # Granting the same role again is a no-op, not an error or a duplicate.
    regrant_resp = await client.post(
        f"/api/v1/admin/users/{target_id}/roles",
        json={"role": "AUCTION_MANAGER"},
        headers=auth_header(admin_token),
    )
    assert regrant_resp.status_code == 200
    assert set(regrant_resp.json()["roles"]) == {"CUSTOMER", "AUCTION_MANAGER"}

    revoke_resp = await client.delete(
        f"/api/v1/admin/users/{target_id}/roles/AUCTION_MANAGER", headers=auth_header(admin_token)
    )
    assert revoke_resp.status_code == 200, revoke_resp.text
    assert revoke_resp.json()["roles"] == ["CUSTOMER"]


async def test_cannot_remove_the_customer_role(client):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")
    _, target_id = await register_and_login(client)
    resp = await client.delete(
        f"/api/v1/admin/users/{target_id}/roles/CUSTOMER", headers=auth_header(admin_token)
    )
    assert resp.status_code == 409


async def test_cannot_remove_own_admin_access(client):
    admin_token, admin_id = await register_and_login_with_mfa(client, role="ADMIN")
    resp = await client.delete(
        f"/api/v1/admin/users/{admin_id}/roles/ADMIN", headers=auth_header(admin_token)
    )
    assert resp.status_code == 409


async def test_role_management_requires_role_manage_permission(client):
    # AUCTION_MANAGER has USER_VIEW nowhere and no ROLE_MANAGE — picking a role that genuinely
    # lacks both lets this assert the right permission is being checked, not just "any auth".
    manager_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    _, target_id = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/admin/users/{target_id}/roles",
        json={"role": "SUPPORT"},
        headers=auth_header(manager_token),
    )
    assert resp.status_code == 403
