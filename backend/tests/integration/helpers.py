"""Shared helpers for integration tests that need a real registered/logged-in user, an
assigned role, a quickly-created auction, or a fake Chapa provider standing in for the real
network calls."""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pyotp
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.integrations.chapa.client import ChapaApiError
from app.modules.payments.provider import (
    DirectChargeResult,
    InitializeResult,
    PaymentMethod,
    VerifyResult,
)
from app.modules.users.models import Role, UserRole

WEBHOOK_SECRET = "test-webhook-secret"
# Must match conftest.py's forced ADMIN_API_KEY override.
ADMIN_API_KEY = "test-only-admin-api-key-not-for-production-0123456789"


def unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def assign_role(user_id: uuid.UUID, role_name: str) -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == role_name))).scalar_one()
        session.add(UserRole(user_id=user_id, role_id=role.id))
        await session.commit()


async def register_and_login(client, *, role: str | None = None) -> tuple[str, uuid.UUID]:
    email = unique_email()
    password = "pin123"
    register_resp = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    assert register_resp.status_code == 201, register_resp.text
    user_id = uuid.UUID(register_resp.json()["id"])
    if role:
        await assign_role(user_id, role)

    login_resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_resp.status_code == 200, login_resp.text
    return login_resp.json()["access_token"], user_id


async def register_and_login_with_mfa(client, *, role: str) -> tuple[str, uuid.UUID]:
    """For a role in MFA_REQUIRED_ROLES (ADMIN/SUPER_ADMIN/FINANCE_MANAGER) — plain
    `register_and_login` returns a token with `mfa_verified=False`, which `require_permission`
    rejects outright for these roles. Walks the real enroll -> enable flow so the token this
    returns actually passes it, the same way a real admin account would."""
    token, user_id = await register_and_login(client, role=role)
    enroll_resp = await client.post("/api/v1/auth/mfa/enroll", headers=auth_header(token))
    assert enroll_resp.status_code == 200, enroll_resp.text
    secret = enroll_resp.json()["secret"]
    code = pyotp.TOTP(secret).now()
    enable_resp = await client.post(
        "/api/v1/auth/mfa/enable", json={"code": code}, headers=auth_header(token)
    )
    assert enable_resp.status_code == 200, enable_resp.text
    return enable_resp.json()["access_token"], user_id


def auth_header(token: str) -> dict[str, str]:
    # Every `/admin/*` route also requires X-Admin-Api-Key (app/middleware/admin_api_key.py)
    # — included unconditionally here rather than per call site, since a non-admin route
    # simply ignores the extra header.
    return {"Authorization": f"Bearer {token}", "X-Admin-Api-Key": ADMIN_API_KEY}


async def auction_payload(*, fee: str = "50.00", min_bid="1.00", max_bid="100.00", **overrides) -> dict:
    now = datetime.now(UTC)
    payload = {
        "title": f"Test Prize {uuid.uuid4().hex[:6]}",
        "participation_fee": fee,
        "currency": "ETB",
        "opens_at": (now - timedelta(minutes=10)).isoformat(),
        "closes_at": (now - timedelta(minutes=5)).isoformat(),
        "min_bid": min_bid,
        "max_bid": max_bid,
        "bid_increment": "0.01",
        "bid_precision": 2,
        "no_winner_policy": "LOWEST_OVERALL_BID",
        "tie_breaking_policy": "EARLIEST_SUBMISSION",
    }
    payload.update(overrides)
    return payload


async def create_and_publish_auction(client, admin_token: str, **payload_overrides) -> str:
    payload = await auction_payload(**payload_overrides)
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=payload, headers=auth_header(admin_token)
    )
    assert create_resp.status_code == 201, create_resp.text
    auction_id = create_resp.json()["id"]
    publish_resp = await client.post(
        f"/api/v1/admin/auctions/{auction_id}/publish", headers=auth_header(admin_token)
    )
    assert publish_resp.status_code == 204
    return auction_id


def sign_webhook(body: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


async def deliver_webhook(client, *, merchant_reference: str):
    raw = json.dumps({"merchant_reference": merchant_reference}).encode()
    return await client.post(
        "/api/v1/webhooks/chapa",
        content=raw,
        headers={"x-chapa-signature": sign_webhook(raw), "content-type": "application/json"},
    )


async def pay_for_bids(client, token: str, auction_id: str, amounts: list[str], fake_provider) -> None:
    """Submits a bid batch and immediately pays it in full via the fake provider + a real
    webhook delivery — the sequence nearly every test needs, now that every bid (not just the
    first) is paid for before it exists."""
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": amounts},
        headers=auth_header(token),
    )
    assert resp.status_code == 200, resp.text
    merchant_reference = fake_provider.initialize_calls[-1]["merchant_reference"]
    fake_provider.set_success(merchant_reference, amount=Decimal(resp.json()["total_amount"]))
    webhook_resp = await deliver_webhook(client, merchant_reference=merchant_reference)
    assert webhook_resp.status_code == 200, webhook_resp.text


async def pay_for_bids_direct_charge(
    client, token: str, auction_id: str, amounts: list[str], fake_provider, *, otp: str | None = None
) -> dict:
    """Same as `pay_for_bids`, but via direct charge (no redirect) — submits the batch with a
    `payment_method` + `phone`, then calls the validate endpoint once to settle it, matching
    what the frontend's poll/OTP step does. Returns the batch-submission response body."""
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids/batch",
        json={"amounts": amounts, "payment_method": "telebirr", "phone": "251911112222"},
        headers=auth_header(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    provider_reference = fake_provider.direct_charge_calls[-1]["merchant_reference"]
    provider_reference = f"FAKE-DC-{provider_reference[:12]}"
    fake_provider.set_direct_charge_success(
        provider_reference,
        internal_reference=body["internal_reference"],
        amount=Decimal(body["total_amount"]),
    )
    validate_resp = await client.post(
        f"/api/v1/payments/{body['internal_reference']}/validate",
        json={"otp": otp},
        headers=auth_header(token),
    )
    assert validate_resp.status_code == 200, validate_resp.text
    return body


@dataclass
class FakePaymentProvider:
    results: dict[str, VerifyResult] = field(default_factory=dict)
    initialize_calls: list[dict] = field(default_factory=list)
    fail_next_initialize: str | None = None  # set to an error message to simulate a Chapa-side rejection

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
        if self.fail_next_initialize:
            message = self.fail_next_initialize
            self.fail_next_initialize = None
            # A real `ChapaApiError` (what `ChapaClient` actually raises) rather than a bare
            # exception — FastAPI's `AppError` handler returns a clean response for this;
            # httpx's test transport re-raises anything only caught by the generic handler.
            raise ChapaApiError(f"Chapa initialize failed: {message}")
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

    # ---- direct charge ----
    direct_charge_calls: list[dict] = field(default_factory=list)
    direct_charge_results: dict[str, VerifyResult] = field(default_factory=dict)
    fail_next_direct_charge: str | None = None
    next_auth_type: str = "USSD"

    async def list_direct_charge_methods(self) -> list[PaymentMethod]:
        return [
            PaymentMethod(slug="telebirr", name="Telebirr"),
            PaymentMethod(slug="mpesa", name="M-Pesa"),
            PaymentMethod(slug="cbebirr", name="CBE Birr"),
        ]

    async def initiate_direct_charge(
        self,
        *,
        payment_method,
        amount,
        currency,
        customer_phone,
        customer_email,
        merchant_reference,
        callback_url,
        return_url,
        idempotency_key,
    ) -> DirectChargeResult:
        self.direct_charge_calls.append(
            {
                "payment_method": payment_method,
                "amount": amount,
                "currency": currency,
                "customer_phone": customer_phone,
                "merchant_reference": merchant_reference,
            }
        )
        if self.fail_next_direct_charge:
            message = self.fail_next_direct_charge
            self.fail_next_direct_charge = None
            raise ChapaApiError(f"Chapa direct charge failed: {message}")
        return DirectChargeResult(
            provider_reference=f"FAKE-DC-{merchant_reference[:12]}", auth_type=self.next_auth_type
        )

    async def validate_direct_charge(
        self, *, provider_reference: str, payment_method: str, otp: str | None
    ) -> VerifyResult:
        return self.direct_charge_results.get(provider_reference) or VerifyResult(
            is_successful=False,
            provider_status="PENDING",
            amount=Decimal("0"),
            currency="ETB",
            merchant_reference="",
            provider_reference=provider_reference,
        )

    def set_direct_charge_success(
        self,
        provider_reference: str,
        *,
        internal_reference: str,
        amount: Decimal,
        currency: str = "ETB",
    ) -> None:
        self.direct_charge_results[provider_reference] = VerifyResult(
            is_successful=True,
            provider_status="SUCCESS",
            amount=amount,
            currency=currency,
            merchant_reference=internal_reference,
            provider_reference=provider_reference,
        )
