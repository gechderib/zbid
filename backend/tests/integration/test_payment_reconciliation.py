"""The sync Celery reconciliation path (workers/tasks/payment_reconciliation.py) is a
deliberate, separate reimplementation of bid-fee granting for payments the webhook never
reached — it can't reuse the async service code (different session type), so it's worth its
own direct coverage rather than trusting it mirrors the async path correctly by inspection
alone.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.integrations.chapa.client import ChapaClient, ChapaVerifyResponse
from app.modules.payments.models import FinancialLedgerEntry, Payment
from app.workers.db import SyncSessionLocal
from app.workers.tasks.payment_reconciliation import reconcile_pending_payments

from .helpers import auth_header, create_and_publish_auction, register_and_login


def _backdate_payment(internal_reference: str, *, minutes: int) -> None:
    with SyncSessionLocal() as session:
        payment = session.execute(
            select(Payment).where(Payment.internal_reference == internal_reference)
        ).scalar_one()
        payment.initiated_at = datetime.now(UTC) - timedelta(minutes=minutes)
        session.commit()


async def test_reconciliation_grants_bid_fee_and_places_bid_when_webhook_never_arrives(
    client, fake_provider, monkeypatch
):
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
    merchant_reference = fake_provider.initialize_calls[0]["merchant_reference"]

    # The reconciliation sweep only looks at payments old enough that a webhook should have
    # already arrived (see _RECONCILE_MIN_AGE_MINUTES) — simulate that by backdating it.
    _backdate_payment(merchant_reference, minutes=5)

    def fake_verify_sync(self, payment_reference: str) -> ChapaVerifyResponse:
        return ChapaVerifyResponse(
            status="SUCCESS",
            amount_minor_units=5000,
            currency="ETB",
            merchant_reference=payment_reference,
            chapa_reference=f"FAKE-{payment_reference[:12]}",
            raw={},
        )

    monkeypatch.setattr(ChapaClient, "verify_transaction_sync", fake_verify_sync)

    # `zbid_test` accumulates payments across the whole test run (no per-test DB reset), so
    # other stale PENDING payments from earlier tests may also get swept here — this only
    # asserts on the one payment and user this test actually created.
    reconcile_pending_payments()

    with SyncSessionLocal() as session:
        payment = session.execute(
            select(Payment).where(Payment.internal_reference == merchant_reference)
        ).scalar_one()
        assert payment.status == "SUCCESS"

    detail = await client.get(f"/api/v1/auctions/{auction_id}", headers=auth_header(token))
    assert detail.json()["my_participation"]["active_bid_count"] == 1

    my_bids = await client.get("/api/v1/me/bids", headers=auth_header(token))
    assert Decimal(my_bids.json()[0]["amount"]) == Decimal("10.00")

    with SyncSessionLocal() as session:
        entries = session.execute(
            select(FinancialLedgerEntry).where(FinancialLedgerEntry.user_id == user_id)
        ).scalars().all()
        assert len(entries) == 1
        assert entries[0].entry_type == "BID_FEE_CREDIT"
        assert entries[0].amount == Decimal("50.00")
