"""End-to-end auction lifecycle: create -> publish -> open -> pay-and-bid -> close -> settle
-> results -> claim, exercised through the real HTTP API plus the Celery task functions
called directly (bypassing the broker — see workers/tasks/auction_lifecycle.py).

Every bid costs its own service fee (there is no free bid, and no separate "join" step), so
almost every test here pays for its bids via the shared `fake_provider` fixture + the
`pay_for_bids` helper (tests/integration/helpers.py) rather than a direct bid endpoint.
"""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import (
    close_due_auctions,
    open_due_auctions,
    settle_auction,
)

from .helpers import (
    auction_payload,
    auth_header,
    create_and_publish_auction,
    deliver_webhook,
    pay_for_bids,
    register_and_login,
)


async def test_full_lowest_unique_bid_auction_lifecycle(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")

    auction_id = await create_and_publish_auction(client, admin_token)

    # Public listing must show a SCHEDULED auction.
    listing = await client.get("/api/v1/auctions")
    assert any(a["id"] == auction_id for a in listing.json())

    opened = open_due_auctions()
    assert opened >= 1

    detail_resp = await client.get(f"/api/v1/auctions/{auction_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["status"] == "OPEN"

    # Three bidders: two tie at 10.00 (not unique), one alone at 15.00 (unique and lowest).
    amounts = ["10.00", "10.00", "15.00"]
    winner_token = None
    loser_token = None
    for amount in amounts:
        token, _user_id = await register_and_login(client)
        await pay_for_bids(client, token, auction_id, [amount], fake_provider)
        if amount == "15.00":
            winner_token = token
        else:
            loser_token = token

    closed = close_due_auctions()
    assert closed >= 1

    settle_auction(auction_id)

    results_resp = await client.get(f"/api/v1/auctions/{auction_id}/results")
    assert results_resp.status_code == 200, results_resp.text
    results = results_resp.json()
    assert results["policy_applied"] == "UNIQUE_LOWEST"
    assert Decimal(results["winning_amount"]) == Decimal("15.00")
    assert results["qualifying_bid_count"] == 1
    assert results["total_bid_count"] == 3

    winner_view = await client.get(
        f"/api/v1/auctions/{auction_id}/results", headers=auth_header(winner_token)
    )
    assert winner_view.json()["i_am_the_winner"] is True
    assert winner_view.json()["claim_payment_status"] == "CREATED"
    loser_view = await client.get(
        f"/api/v1/auctions/{auction_id}/results", headers=auth_header(loser_token)
    )
    assert loser_view.json()["i_am_the_winner"] is False
    assert loser_view.json()["claim_payment_status"] is None

    # Settlement must be idempotent: calling it again must not change the result or crash.
    settle_auction(auction_id)
    results_resp_again = await client.get(f"/api/v1/auctions/{auction_id}/results")
    assert results_resp_again.json() == results

    final_detail = await client.get(f"/api/v1/auctions/{auction_id}")
    assert final_detail.json()["status"] == "COMPLETED"

    # The winner can now pay their own winning bid amount to claim the prize.
    claim_resp = await client.post(
        f"/api/v1/auctions/{auction_id}/claim", headers=auth_header(winner_token)
    )
    assert claim_resp.status_code == 200, claim_resp.text
    claim_body = claim_resp.json()
    assert Decimal(claim_body["amount"]) == Decimal("15.00")
    assert claim_body["checkout_url"]

    # A non-winner can never claim.
    denied = await client.post(
        f"/api/v1/auctions/{auction_id}/claim", headers=auth_header(loser_token)
    )
    assert denied.status_code == 403


async def test_bid_validation_rejects_out_of_range_and_wrong_precision(client, fake_provider):
    """`bid_increment` is still enforced when an admin configures a coarser-than-default one
    (here 1.00, so "5.50" isn't reachable from a min_bid of 5.00 but "6.00" is) — the
    *default* increment used elsewhere in this file is 0.01, which never blocks a normal
    2-decimal bid. Every invalid amount here must be rejected before any payment is attempted."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(
        client, admin_token, min_bid="5.00", max_bid="50.00", bid_increment="1.00"
    )
    open_due_auctions()

    token, _ = await register_and_login(client)

    too_low = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["1.00"]},
        headers=auth_header(token),
    )
    assert too_low.status_code == 422

    too_many_decimals = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.001"]},
        headers=auth_header(token),
    )
    assert too_many_decimals.status_code == 422

    not_on_increment = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["5.50"]},
        headers=auth_header(token),
    )
    assert not_on_increment.status_code == 422

    # None of the rejected amounts above ever reached payment initialization.
    assert fake_provider.initialize_calls == []

    valid = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["6.00"]},
        headers=auth_header(token),
    )
    assert valid.status_code == 200, valid.text
    assert valid.json()["checkout_url"]


async def test_invalid_amount_never_creates_a_participant(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token)
    open_due_auctions()

    token, _ = await register_and_login(client)
    # Too many decimal places (precision allows at most 2).
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.123"]},
        headers=auth_header(token),
    )
    assert resp.status_code == 422

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["is_participant"] is False
    assert fake_provider.initialize_calls == []


async def test_duplicate_active_bid_rejected_when_edit_not_allowed(client, fake_provider):
    """Single-bid-per-person is no longer the default (see `test_multiple_bids_allowed_up_to_cap`
    below), but an admin can still configure an auction this way, and that must still work."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, allow_multiple_bids=False)
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["10.00"], fake_provider)

    second = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["20.00"]},
        headers=auth_header(token),
    )
    assert second.status_code == 409


async def test_multiple_bids_allowed_up_to_cap(client, fake_provider):
    """New default business rule: a person can place more than one bid on an auction, up to
    an admin-configured cap (default 100) — not just a single, immutable bid — and each one
    is charged its own service fee."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, max_bids_per_user=2)
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["10.00", "20.00"], fake_provider)

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["active_bid_count"] == 2

    # The cap is enforced *before* charging — a third bid is refused outright.
    third = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["30.00"]},
        headers=auth_header(token),
    )
    assert third.status_code == 409


async def test_batch_request_cannot_contain_duplicate_amounts(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token)
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00", "10.00"]},
        headers=auth_header(token),
    )
    assert resp.status_code == 422


async def test_bid_batch_pays_service_fee_times_count(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00", "20.00", "30.00"]},
        headers=auth_header(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["bid_count"] == 3
    assert Decimal(body["service_fee"]) == Decimal("50.00")
    assert Decimal(body["total_amount"]) == Decimal("150.00")
    assert fake_provider.initialize_calls[0]["amount"] == Decimal("150.00")


async def test_zero_fee_auction_is_rejected(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    resp = await client.post(
        "/api/v1/admin/auctions",
        json=await auction_payload(fee="0"),
        headers=auth_header(admin_token),
    )
    assert resp.status_code == 422


async def test_no_unique_bid_house_keeps_prize_end_to_end(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(
        client, admin_token, no_winner_policy="HOUSE_KEEPS_PRIZE"
    )
    open_due_auctions()

    for _ in range(2):
        token, _ = await register_and_login(client)
        await pay_for_bids(client, token, auction_id, ["10.00"], fake_provider)

    close_due_auctions()
    settle_auction(auction_id)

    results = (await client.get(f"/api/v1/auctions/{auction_id}/results")).json()
    assert results["policy_applied"] == "HOUSE_KEEPS_PRIZE"
    assert results["winning_amount"] is None


async def test_draft_auction_is_not_publicly_visible(client):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await auction_payload(), headers=auth_header(admin_token)
    )
    auction_id = create_resp.json()["id"]

    detail_resp = await client.get(f"/api/v1/auctions/{auction_id}")
    assert detail_resp.status_code == 404

    listing = await client.get("/api/v1/auctions")
    assert all(a["id"] != auction_id for a in listing.json())


async def test_non_auction_manager_cannot_create_auction(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.post(
        "/api/v1/admin/auctions", json=await auction_payload(), headers=auth_header(token)
    )
    assert resp.status_code == 403


async def test_claimed_prize_cannot_be_claimed_twice(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token)
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["10.00"], fake_provider)

    close_due_auctions()
    settle_auction(auction_id)

    claim_resp = await client.post(f"/api/v1/auctions/{auction_id}/claim", headers=auth_header(token))
    assert claim_resp.status_code == 200, claim_resp.text
    merchant_reference = fake_provider.initialize_calls[-1]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal(claim_resp.json()["amount"]))
    webhook_resp = await deliver_webhook(client, merchant_reference=merchant_reference)
    assert webhook_resp.status_code == 200, webhook_resp.text

    result = await client.get(
        f"/api/v1/auctions/{auction_id}/results", headers=auth_header(token)
    )
    assert result.json()["claim_payment_status"] == "SUCCESS"

    again = await client.post(f"/api/v1/auctions/{auction_id}/claim", headers=auth_header(token))
    assert again.status_code == 409
