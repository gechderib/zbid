"""Admin auction list/detail — unlike the public endpoints, these include DRAFT auctions and
surface each participant's phone/email alongside their bids, for the admin dashboard."""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import open_due_auctions

from .helpers import (
    auction_payload,
    auth_header,
    create_and_publish_auction,
    pay_for_bids,
    register_and_login,
)


async def test_admin_list_includes_draft_auctions(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await auction_payload(), headers=auth_header(admin_token)
    )
    auction_id = create_resp.json()["id"]

    listing = await client.get("/api/v1/admin/auctions", headers=auth_header(admin_token))
    assert listing.status_code == 200, listing.text
    body = listing.json()
    item = next(i for i in body["items"] if i["id"] == auction_id)
    assert item["status"] == "DRAFT"
    assert item["participant_count"] == 0
    assert body["total"] >= 1


async def test_admin_list_filters_by_status(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await auction_payload(), headers=auth_header(admin_token)
    )
    auction_id = create_resp.json()["id"]

    listing = await client.get(
        "/api/v1/admin/auctions", params={"status": "DRAFT"}, headers=auth_header(admin_token)
    )
    assert any(i["id"] == auction_id for i in listing.json()["items"])

    listing_open = await client.get(
        "/api/v1/admin/auctions", params={"status": "OPEN"}, headers=auth_header(admin_token)
    )
    assert all(i["id"] != auction_id for i in listing_open.json()["items"])


async def test_admin_list_requires_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/auctions", headers=auth_header(token))
    assert resp.status_code == 403


async def test_admin_detail_shows_participants_and_bids(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, user_id = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["12.34", "23.45"], fake_provider)

    detail = await client.get(
        f"/api/v1/admin/auctions/{auction_id}", headers=auth_header(admin_token)
    )
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["status"] == "OPEN"
    assert len(body["participants"]) == 1
    participant = body["participants"][0]
    assert participant["user_id"] == str(user_id)
    assert participant["email"] is not None
    amounts = sorted(Decimal(b["amount"]) for b in participant["bids"])
    assert amounts == [Decimal("12.34"), Decimal("23.45")]
    assert all(b["status"] == "ACTIVE" for b in participant["bids"])


async def test_admin_detail_not_found(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    resp = await client.get(
        "/api/v1/admin/auctions/00000000-0000-0000-0000-000000000000",
        headers=auth_header(admin_token),
    )
    assert resp.status_code == 404


async def test_admin_detail_requires_permission(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token)

    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get(f"/api/v1/admin/auctions/{auction_id}", headers=auth_header(token))
    assert resp.status_code == 403
