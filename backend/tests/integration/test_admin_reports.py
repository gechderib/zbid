"""Admin reports summary — read-only aggregates across auctions/users/payments. Exercises
the real settlement path (not just a fake payment row) so `recent_completed_auctions` and
`total_revenue` reflect an auction that actually went through open -> bid -> close -> settle."""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import (
    close_due_auctions,
    open_due_auctions,
    settle_auction,
)

from .helpers import (
    auth_header,
    create_and_publish_auction,
    pay_for_bids,
    register_and_login,
    register_and_login_with_mfa,
)


async def test_requires_reports_view_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/reports/summary", headers=auth_header(token))
    assert resp.status_code == 403

    manager_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    resp2 = await client.get("/api/v1/admin/reports/summary", headers=auth_header(manager_token))
    assert resp2.status_code == 403


async def test_admin_can_view_reports_summary_reflecting_a_real_settlement(client, fake_provider):
    admin_token, _ = await register_and_login_with_mfa(client, role="ADMIN")
    manager_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, manager_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["18.00"], fake_provider)

    close_due_auctions()
    settle_auction(auction_id)

    resp = await client.get("/api/v1/admin/reports/summary", headers=auth_header(admin_token))
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["total_auctions"] >= 1
    assert body["auctions_by_status"].get("COMPLETED", 0) >= 1
    assert body["payments_by_status"].get("SUCCESS", 0) >= 1
    assert Decimal(body["total_revenue"]) >= Decimal("50.00")
    assert any(a["id"] == auction_id for a in body["recent_completed_auctions"])
    settled = next(a for a in body["recent_completed_auctions"] if a["id"] == auction_id)
    assert settled["participant_count"] == 1
    assert Decimal(settled["winning_amount"]) == Decimal("18.00")
