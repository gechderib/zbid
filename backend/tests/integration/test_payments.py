"""End-to-end payment flow using a FakePaymentProvider in place of real Chapa network calls —
docs/payment-flow.md. Exercises: initiation on join, webhook-driven settlement, webhook
signature/dedup/mismatch handling, and the return_url polling path.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.modules.payments.dependencies import get_payment_provider
from app.modules.payments.models import FinancialLedgerEntry
from app.modules.payments.provider import InitializeResult, VerifyResult

from .helpers import auth_header, create_and_publish_auction, register_and_login

WEBHOOK_SECRET = "test-webhook-secret"


@dataclass
class FakePaymentProvider:
    results: dict[str, VerifyResult] = field(default_factory=dict)
    initialize_calls: list[dict] = field(default_factory=list)

    async def initialize(
        self,
        *,
        amount,
        currency,
        merchant_reference,
        customer_email,
        customer_phone,
        callback_url,
        return_url,
        title,
        description,
    ) -> InitializeResult:
        self.initialize_calls.append(
            {"amount": amount, "currency": currency, "merchant_reference": merchant_reference}
        )
        return InitializeResult(
            checkout_url=f"https://checkout.fake/{merchant_reference}",
            provider_reference=f"FAKE-{merchant_reference[:12]}",
        )

    async def verify(self, merchant_reference: str) -> VerifyResult:
        return self.results.get(merchant_reference) or VerifyResult(
            is_successful=False,
            provider_status="PENDING",
            amount=Decimal("0"),
            currency="ETB",
            merchant_reference=merchant_reference,
            provider_reference="",
        )

    def set_success(self, merchant_reference: str, *, amount: Decimal, currency: str = "ETB") -> None:
        self.results[merchant_reference] = VerifyResult(
            is_successful=True,
            provider_status="SUCCESS",
            amount=amount,
            currency=currency,
            merchant_reference=merchant_reference,
            provider_reference=f"FAKE-{merchant_reference[:12]}",
        )

    def set_failed(self, merchant_reference: str) -> None:
        self.results[merchant_reference] = VerifyResult(
            is_successful=False,
            provider_status="FAILED",
            amount=Decimal("0"),
            currency="ETB",
            merchant_reference=merchant_reference,
            provider_reference="",
        )


@pytest.fixture
def fake_provider(app):
    provider = FakePaymentProvider()
    app.dependency_overrides[get_payment_provider] = lambda: provider
    yield provider
    app.dependency_overrides.pop(get_payment_provider, None)


def _sign(body: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


async def _ledger_entries_for(user_id) -> list[FinancialLedgerEntry]:
    async with AsyncSessionLocal() as session:
        rows = (
            await session.execute(
                select(FinancialLedgerEntry).where(FinancialLedgerEntry.user_id == user_id)
            )
        ).scalars().all()
        return list(rows)


async def test_join_paid_auction_initializes_payment_and_returns_checkout_url(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")

    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, user_id = await register_and_login(client)
    join_resp = await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
    assert join_resp.status_code == 200, join_resp.text
    body = join_resp.json()
    assert body["status"] == "PENDING_PAYMENT"
    assert body["payment_required"] is True
    assert body["checkout_url"] == f"https://checkout.fake/{fake_provider.initialize_calls[0]['merchant_reference']}"
    assert fake_provider.initialize_calls[0]["amount"] == Decimal("50.00")

    # Bidding must be refused until payment succeeds.
    bid_resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.00"}, headers=auth_header(token)
    )
    assert bid_resp.status_code == 403


async def test_webhook_success_grants_eligibility_and_credits_ledger_exactly_once(
    client, fake_provider
):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")

    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, user_id = await register_and_login(client)
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal("50.00"))

    body = {"merchant_reference": merchant_reference, "event": "payment.success", "status": "success"}
    raw = json.dumps(body).encode()
    signature = _sign(raw)

    webhook_resp = await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": signature, "content-type": "application/json"},
    )
    assert webhook_resp.status_code == 200, webhook_resp.text

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["status"] == "ELIGIBLE"

    entries = await _ledger_entries_for(user_id)
    assert len(entries) == 1
    assert entries[0].amount == Decimal("50.00")
    assert entries[0].entry_type == "PARTICIPATION_FEE_CREDIT"

    # Can now bid.
    bid_resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.00"}, headers=auth_header(token)
    )
    assert bid_resp.status_code == 201

    # Duplicate webhook delivery (same signature+body) must not double-credit.
    duplicate_resp = await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": signature, "content-type": "application/json"},
    )
    assert duplicate_resp.status_code == 200
    assert duplicate_resp.json()["status"] == "duplicate_ignored"
    entries_after = await _ledger_entries_for(user_id)
    assert len(entries_after) == 1


async def test_webhook_invalid_signature_rejected_and_not_processed(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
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
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    # Provider claims success but for the wrong amount — must not be trusted.
    fake_provider.set_success(merchant_reference, amount=Decimal("5.00"))

    raw = json.dumps({"merchant_reference": merchant_reference}).encode()
    signature = _sign(raw)
    resp = await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": signature, "content-type": "application/json"},
    )
    assert resp.status_code == 200

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["status"] == "PENDING_PAYMENT"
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
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal("50.00"))

    me_payments = await client.get("/api/v1/me/payments", headers=auth_header(token))
    payment_id = me_payments.json()[0]["id"]
    assert me_payments.json()[0]["status"] == "PENDING"

    poll_resp = await client.get(f"/api/v1/payments/{payment_id}", headers=auth_header(token))
    assert poll_resp.status_code == 200
    assert poll_resp.json()["status"] == "SUCCESS"

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["status"] == "ELIGIBLE"


async def test_repeated_join_returns_same_payment_not_a_new_one(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(client, admin_token, fee="50.00")
    from app.workers.tasks.auction_lifecycle import open_due_auctions

    open_due_auctions()

    token, _ = await register_and_login(client)
    first = await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))
    second = await client.post(f"/api/v1/auctions/{auction_id}/join", headers=auth_header(token))

    assert first.json()["checkout_url"] == second.json()["checkout_url"]
    # The second join must reuse the existing open payment rather than calling the provider
    # again — no duplicate Chapa-side transaction for one logical join.
    assert len(fake_provider.initialize_calls) == 1
    me_payments = await client.get("/api/v1/me/payments", headers=auth_header(token))
    assert len(me_payments.json()) == 1
