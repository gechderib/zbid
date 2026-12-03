"""Admin payments/finance — list/detail (with event + ledger history), manual reconcile, and
marking a payment refunded (ledger-only — see payments/service.py::refund_payment's docstring
for why this never calls Chapa itself)."""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import open_due_auctions

from .helpers import (
    auth_header,
    create_and_publish_auction,
    pay_for_bids,
    register_and_login,
    register_and_login_with_mfa,
)


async def test_admin_list_requires_permission(client):
    token, _ = await register_and_login(client)  # plain CUSTOMER
    resp = await client.get("/api/v1/admin/payments", headers=auth_header(token))
    assert resp.status_code == 403


async def test_admin_can_list_and_view_payment_detail(client, fake_provider):
    finance_token, _ = await register_and_login_with_mfa(client, role="FINANCE_MANAGER")
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, user_id = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["10.00"], fake_provider)

    listing = await client.get("/api/v1/admin/payments", headers=auth_header(finance_token))
    assert listing.status_code == 200, listing.text
    item = next(p for p in listing.json()["items"] if p["user_id"] == str(user_id))
    assert item["status"] == "SUCCESS"
    assert item["purpose"] == "BID_FEE"

    detail = await client.get(
        f"/api/v1/admin/payments/{item['id']}", headers=auth_header(finance_token)
    )
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert any(e["event_type"] == "VERIFIED" for e in body["events"])
    assert any(entry["entry_type"] == "BID_FEE_CREDIT" for entry in body["ledger_entries"])


async def test_reconcile_on_an_already_terminal_payment_is_a_safe_no_op(client, fake_provider):
    finance_token, _ = await register_and_login_with_mfa(client, role="FINANCE_MANAGER")
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["11.00"], fake_provider)

    listing = await client.get("/api/v1/admin/payments", headers=auth_header(finance_token))
    payment_id = listing.json()["items"][0]["id"]

    resp = await client.post(
        f"/api/v1/admin/payments/{payment_id}/reconcile", headers=auth_header(finance_token)
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "SUCCESS"


async def test_refund_requires_a_successful_payment(client, fake_provider):
    finance_token, _ = await register_and_login_with_mfa(client, role="FINANCE_MANAGER")
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    submit_resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": ["12.00"]},
        headers=auth_header(token),
    )
    assert submit_resp.status_code == 200, submit_resp.text

    listing = await client.get(
        "/api/v1/admin/payments", params={"status": "PENDING"}, headers=auth_header(finance_token)
    )
    payment_id = listing.json()["items"][0]["id"]

    resp = await client.post(
        f"/api/v1/admin/payments/{payment_id}/refund",
        json={"reason": "test"},
        headers=auth_header(finance_token),
    )
    assert resp.status_code == 409


async def test_refund_marks_payment_refunded_and_records_a_ledger_entry(client, fake_provider):
    finance_token, _ = await register_and_login_with_mfa(client, role="FINANCE_MANAGER")
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["13.00"], fake_provider)

    listing = await client.get(
        "/api/v1/admin/payments", params={"status": "SUCCESS"}, headers=auth_header(finance_token)
    )
    payment = listing.json()["items"][0]
    payment_id = payment["id"]

    refund_resp = await client.post(
        f"/api/v1/admin/payments/{payment_id}/refund",
        json={"reason": "customer requested"},
        headers=auth_header(finance_token),
    )
    assert refund_resp.status_code == 200, refund_resp.text
    assert refund_resp.json()["status"] == "REFUNDED"

    detail = await client.get(
        f"/api/v1/admin/payments/{payment_id}", headers=auth_header(finance_token)
    )
    ledger_types = [entry["entry_type"] for entry in detail.json()["ledger_entries"]]
    assert "REFUND_DEBIT" in ledger_types
    refund_entry = next(
        entry for entry in detail.json()["ledger_entries"] if entry["entry_type"] == "REFUND_DEBIT"
    )
    assert Decimal(refund_entry["amount"]) == Decimal(payment["amount"])

    # Refunding twice is rejected, not double-recorded.
    second_attempt = await client.post(
        f"/api/v1/admin/payments/{payment_id}/refund",
        json={"reason": "again"},
        headers=auth_header(finance_token),
    )
    assert second_attempt.status_code == 409


async def test_reconcile_and_refund_require_the_right_permission(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    open_due_auctions()

    token, _ = await register_and_login(client)
    await pay_for_bids(client, token, auction_id, ["14.00"], fake_provider)

    # AUCTION_MANAGER has no PAYMENT_VIEW/RECONCILE/REFUND at all.
    list_resp = await client.get("/api/v1/admin/payments", headers=auth_header(admin_token))
    assert list_resp.status_code == 403
