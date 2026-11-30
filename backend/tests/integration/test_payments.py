"""End-to-end payment flow using the shared `fake_provider` fixture in place of real Chapa
network calls — docs/payment-flow.md. Exercises: bid-fee payment initiation, webhook-driven
settlement, webhook signature/dedup/mismatch handling, and the return_url polling path.
"""

from __future__ import annotations

import json
from decimal import Decimal

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.modules.payments.models import FinancialLedgerEntry

from .helpers import (
    auth_header,
    create_and_publish_auction,
    deliver_webhook,
    register_and_login,
    sign_webhook,
)


async def _ledger_entries_for(user_id) -> list[FinancialLedgerEntry]:
    async with AsyncSessionLocal() as session:
        rows = (
            await session.execute(
                select(FinancialLedgerEntry).where(FinancialLedgerEntry.user_id == user_id)
            )
        ).scalars().all()
        return list(rows)


async def test_bid_batch_initializes_payment_and_returns_checkout_url(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")

    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, user_id = await register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["checkout_url"] == f"https://checkout.fake/{fake_provider.initialize_calls[0]['merchant_reference']}"
    assert fake_provider.initialize_calls[0]["amount"] == Decimal("50.00")

    # Nothing is placed until the payment actually succeeds.
    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["is_participant"] is False


async def test_webhook_success_grants_bids_and_credits_ledger_exactly_once(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")

    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, user_id = await register_and_login(client)
    await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal("50.00"))

    webhook_resp = await deliver_webhook(client, merchant_reference=merchant_reference)
    assert webhook_resp.status_code == 200, webhook_resp.text

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["active_bid_count"] == 1

    entries = await _ledger_entries_for(user_id)
    assert len(entries) == 1
    assert entries[0].amount == Decimal("50.00")
    assert entries[0].entry_type == "BID_FEE_CREDIT"

    my_bids = await client.get("/api/v1/me/bids", headers=auth_header(token))
    assert Decimal(my_bids.json()[0]["amount"]) == Decimal("10.00")

    # Duplicate webhook delivery (same signature+body) must not double-credit or double-bid.
    raw = json.dumps({"merchant_reference": merchant_reference}).encode()
    duplicate_resp = await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": sign_webhook(raw), "content-type": "application/json"},
    )
    assert duplicate_resp.status_code == 200
    assert duplicate_resp.json()["status"] == "duplicate_ignored"
    entries_after = await _ledger_entries_for(user_id)
    assert len(entries_after) == 1
    detail_after = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail_after.json()["my_participation"]["active_bid_count"] == 1


async def test_webhook_invalid_signature_rejected_and_not_processed(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal("50.00"))

    raw = json.dumps({"merchant_reference": merchant_reference}).encode()
    resp = await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": "0" * 64, "content-type": "application/json"},
    )
    assert resp.status_code == 401


async def test_webhook_amount_mismatch_does_not_credit(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, user_id = await register_and_login(client)
    await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    # Provider claims success but for the wrong amount — must not be trusted.
    fake_provider.set_success(merchant_reference, amount=Decimal("5.00"))

    resp = await deliver_webhook(client, merchant_reference=merchant_reference)
    assert resp.status_code == 200

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["is_participant"] is False
    assert await _ledger_entries_for(user_id) == []


async def test_return_url_polling_also_triggers_verification(client, fake_provider):
    """Simulates the user returning from Chapa's checkout before any webhook has arrived —
    the GET /payments/{id} polling endpoint must independently verify and apply, never just
    trust that the user reached the return page (docs/payment-flow.md §4 step 7)."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal("50.00"))

    me_payments = await client.get("/api/v1/me/payments", headers=auth_header(token))
    payment_id = me_payments.json()[0]["id"]
    assert me_payments.json()[0]["status"] == "PENDING"

    poll_resp = await client.get(f"/api/v1/payments/{payment_id}", headers=auth_header(token))
    assert poll_resp.status_code == 200
    assert poll_resp.json()["status"] == "SUCCESS"

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["active_bid_count"] == 1


async def test_second_batch_while_one_is_pending_resumes_the_same_payment(client, fake_provider):
    """A second attempt while a real, still-payable checkout is already open must resume it
    (same checkout_url, no second Chapa-side transaction) rather than error out — this is what
    protects a user whose first response never arrived (e.g. a dropped connection) from being
    locked out until the pending payment expires."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    first = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    assert first.status_code == 200, first.text

    second = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["20.00"]},
        headers=auth_header(token),
    )
    assert second.status_code == 200, second.text
    assert second.json()["checkout_url"] == first.json()["checkout_url"]
    # Still reflects the first (actually charged) attempt's amount — "20.00" was never paid for.
    assert second.json()["bid_count"] == 1

    # No second Chapa-side transaction was ever started.
    assert len(fake_provider.initialize_calls) == 1
    me_payments = await client.get("/api/v1/me/payments", headers=auth_header(token))
    assert len(me_payments.json()) == 1


async def test_failed_initialize_does_not_block_the_next_attempt(client, fake_provider):
    """Real bug this guards: Chapa rejecting the request (e.g. a malformed phone number) left
    a dead payment with no checkout_url that then permanently blocked every later attempt with
    a 409 — a paid-for-nothing dead end the user could never recover from on their own."""
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    fake_provider.fail_next_initialize = "phone number is not valid for country code 251"
    failed = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    assert failed.status_code == 502

    retry = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["10.00"]},
        headers=auth_header(token),
    )
    assert retry.status_code == 200, retry.text
    assert retry.json()["checkout_url"]
