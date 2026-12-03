"""Admin settings — a DB-backed singleton row with two genuinely-enforced knobs
(max_bids_per_batch actually caps `/bids/batch`; maintenance_mode is publicly readable), plus
a read-only snapshot of the env-configured admin-network security settings."""

from __future__ import annotations

from app.workers.tasks.auction_lifecycle import open_due_auctions

from .helpers import (
    auth_header,
    create_and_publish_auction,
    register_and_login,
    register_and_login_with_mfa,
)


async def test_requires_settings_view_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/settings", headers=auth_header(token))
    assert resp.status_code == 403

    manager_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    resp2 = await client.get("/api/v1/admin/settings", headers=auth_header(manager_token))
    assert resp2.status_code == 403


async def test_admin_can_view_but_not_update_settings(client):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")

    get_resp = await client.get("/api/v1/admin/settings", headers=auth_header(admin_token))
    assert get_resp.status_code == 200, get_resp.text
    assert "max_bids_per_batch" in get_resp.json()["app_settings"]
    assert "admin_access_restriction_enabled" in get_resp.json()["security_config"]

    patch_resp = await client.patch(
        "/api/v1/admin/settings",
        json={"maintenance_mode": True},
        headers=auth_header(admin_token),
    )
    assert patch_resp.status_code == 403


async def test_super_admin_can_update_settings(client):
    super_admin_token, _ = await register_and_login_with_mfa(client, role="SUPER_ADMIN")

    try:
        patch_resp = await client.patch(
            "/api/v1/admin/settings",
            json={"maintenance_mode": True, "maintenance_message": "Down for upgrades"},
            headers=auth_header(super_admin_token),
        )
        assert patch_resp.status_code == 200, patch_resp.text
        assert patch_resp.json()["maintenance_mode"] is True

        public_resp = await client.get("/api/v1/settings/maintenance")
        assert public_resp.status_code == 200
        assert public_resp.json() == {
            "maintenance_mode": True,
            "maintenance_message": "Down for upgrades",
        }
    finally:
        # Shared singleton row — restore it even on failure so it doesn't bleed into other
        # tests sharing the same DB.
        await client.patch(
            "/api/v1/admin/settings",
            json={"maintenance_mode": False, "maintenance_message": None},
            headers=auth_header(super_admin_token),
        )


async def test_max_bids_per_batch_is_actually_enforced(client, fake_provider):
    super_admin_token, _ = await register_and_login_with_mfa(client, role="SUPER_ADMIN")
    await client.patch(
        "/api/v1/admin/settings",
        json={"max_bids_per_batch": 2},
        headers=auth_header(super_admin_token),
    )
    try:
        admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
        auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
        open_due_auctions()

        token, _ = await register_and_login(client)
        resp = await client.post(
            f"/api/v1/auctions/{auction_id}/bids/batch",
            json={"amounts": ["10.00", "11.00", "12.00"]},
            headers=auth_header(token),
        )
        assert resp.status_code == 409
    finally:
        # The setting is a shared singleton row in the same DB every other test runs against
        # — restore it even if an assertion above failed, so this test can't break unrelated
        # ones that submit larger batches later in the run.
        await client.patch(
            "/api/v1/admin/settings",
            json={"max_bids_per_batch": 100},
            headers=auth_header(super_admin_token),
        )
