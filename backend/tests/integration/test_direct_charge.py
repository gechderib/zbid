"""Chapa direct charge (docs.chapa.global/docs/v2/direct-charge/initiate-payment) — the
in-app pay flow that replaces redirecting to a hosted checkout page: initiate, poll/validate,
and the same money-safety guarantees as the hosted-checkout path (idempotency, no double
crediting, no charge-without-placing-the-bid).
"""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import open_due_auctions

from .helpers import (
    auth_header,
    create_and_publish_auction,
    pay_for_bids_direct_charge,
    register_and_login,
)


async def test_lists_only_direct_charge_capable_methods(client, fake_provider):
    token, _ = await register_and_login(client)
    resp = await client.get("/api/v1/payments/methods", headers=auth_header(token))
    assert resp.status_code == 200, resp.text
    slugs = {m["slug"] for m in resp.json()}
    assert slugs == {"telebirr", "mpesa", "cbebirr"}


async def test_direct_charge_requires_a_phone_number(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


async def test_direct_charge_initiate_returns_no_checkout_url(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr", "phone": "0911112222"},
        headers=auth_header(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["checkout_url"] is None
    assert body["direct_charge_auth_type"] == "USSD"
    assert body["internal_reference"]
    assert fake_provider.direct_charge_calls[0]["customer_phone"] == "251911112222"


async def test_polling_before_approval_places_no_bid_yet(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr", "phone": "251911112222"},
        headers=auth_header(token),
    )
    reference = resp.json()["internal_reference"]

    poll_resp = await client.post(
        f"/api/v1/payments/{reference}/validate", json={}, headers=auth_header(token)
    )
    assert poll_resp.status_code == 200, poll_resp.text
    assert poll_resp.json()["status"] == "PENDING"

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["is_participant"] is False


async def test_validating_success_places_the_bid_and_credits_the_ledger(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, user_id = await register_and_login(client)
    await pay_for_bids_direct_charge(client, token, auction_id, ["10.00"], fake_provider)

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["active_bid_count"] == 1

    my_bids = await client.get("/api/v1/me/bids", headers=auth_header(token))
    assert Decimal(my_bids.json()[0]["amount"]) == Decimal("10.00")


async def test_a_failed_initiate_does_not_block_the_next_direct_charge_attempt(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    fake_provider.fail_next_direct_charge = "insufficient wallet balance"
    failed = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr", "phone": "251911112222"},
        headers=auth_header(token),
    )
    assert failed.status_code == 400

    retry = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr", "phone": "251911112222"},
        headers=auth_header(token),
    )
    assert retry.status_code == 200, retry.text


async def test_cannot_validate_a_hosted_checkout_payment_as_a_direct_charge(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    # The hosted-checkout response doesn't include internal_reference directly, so derive it
    # the same way the return_url does.
    import re

    match = re.search(r"checkout\.fake/(.+)$", resp.json()["checkout_url"])
    assert match is not None
    internal_reference = match.group(1)

    validate_resp = await client.post(
        f"/api/v1/payments/{internal_reference}/validate", json={}, headers=auth_header(token)
    )
    assert validate_resp.status_code == 409


async def test_cannot_validate_someone_elses_payment(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    owner_token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"], "payment_method": "telebirr", "phone": "251911112222"},
        headers=auth_header(owner_token),
    )
    reference = resp.json()["internal_reference"]

    other_token, _ = await register_and_login(client)
    resp2 = await client.post(
        f"/api/v1/payments/{reference}/validate", json={}, headers=auth_header(other_token)
    )
    assert resp2.status_code == 404
