"""Low-level Chapa v2 HTTP client — docs/payment-flow.md.

Only `modules/payments/chapa_provider.py` imports this module. Endpoints, fields, and the
webhook signature scheme here were verified against Chapa's own v2 documentation
(docs.chapa.global/docs/v2/...) as of 2026-11-27 — see docs/payment-flow.md for citations and
for the one open item (exact amount-unit conversion) that must be re-confirmed against a live
sandbox call before this goes anywhere near production traffic.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import httpx

from app.core.exceptions import AppError


class ChapaApiError(AppError):
    # Not 502: any Cloudflare-fronted deployment (including a `trycloudflare.com` quick
    # tunnel) replaces a 502/504/52x origin response with its own branded interstitial page,
    # discarding the real JSON body here — breaking error display for exactly the payment
    # failures this exists to surface. 400 is never intercepted that way.
    status_code = 400
    error_code = "CHAPA_API_ERROR"


# Chapa v2 docs: "`10000` represents 100 ETB when the currency is ETB" — i.e. amounts are
# sent as integer minor units (cents) for ETB. Only ETB is supported until this is reconfirmed
# per-currency against a live sandbox call (docs/payment-flow.md §4).
_SUPPORTED_MINOR_UNIT_EXPONENTS = {"ETB": 2}


def to_chapa_minor_units(amount: Decimal, currency: str) -> int:
    exponent = _SUPPORTED_MINOR_UNIT_EXPONENTS.get(currency.upper())
    if exponent is None:
        raise ChapaApiError(f"Unsupported currency for Chapa minor-unit conversion: {currency}")
    scaled = (amount * (10**exponent)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(scaled)


def from_chapa_minor_units(value: int | str, currency: str) -> Decimal:
    exponent = _SUPPORTED_MINOR_UNIT_EXPONENTS.get(currency.upper())
    if exponent is None:
        raise ChapaApiError(f"Unsupported currency for Chapa minor-unit conversion: {currency}")
    scale = Decimal(1).scaleb(-exponent)
    result: Decimal = (Decimal(value) / (10**exponent)).quantize(scale)
    return result


@dataclass(frozen=True)
class ChapaInitializeResponse:
    checkout_url: str
    chapa_reference: str
    raw: dict[str, Any]


@dataclass(frozen=True)
class ChapaVerifyResponse:
    status: str  # SUCCESS | PENDING | FAILED | CANCELLED | INCOMPLETE | BLOCKED | AUTH_NEEDED
    amount_minor_units: int
    currency: str
    merchant_reference: str
    chapa_reference: str
    raw: dict[str, Any]


@dataclass(frozen=True)
class ChapaPaymentMethod:
    """One entry from GET /v2/payments/methods — docs.chapa.global/docs/v2/integrations/payment-methods."""

    slug: str
    name: str
    is_mobile_money: bool
    can_process_direct_charge: bool
    min_amount_minor_units: int | None
    max_amount_minor_units: int | None


@dataclass(frozen=True)
class ChapaDirectChargeInitResponse:
    """From POST /v2/payments/direct — docs.chapa.global/docs/v2/direct-charge/initiate-payment.
    `auth_type` tells the caller what to do next: a USSD-style method needs the customer to
    approve a prompt on their phone (then poll validate with no OTP); others need an OTP
    submitted to validate instead. `payment_status` here is never trusted as a final result —
    only a later validate/verify call's `status` is."""

    chapa_reference: str
    auth_type: str
    payment_status: str
    expires_at: str | None
    raw: dict[str, Any]


class ChapaClient:
    def __init__(self, *, base_url: str, private_key: str, timeout: float = 15.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._private_key = private_key
        self._timeout = timeout

    def _headers(self, *, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._private_key}",
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    async def initialize_transaction(
        self,
        *,
        amount_minor_units: int,
        currency: str,
        merchant_reference: str,
        customer_email: str | None,
        customer_phone: str | None,
        callback_url: str,
        return_url: str,
        title: str,
        description: str,
    ) -> ChapaInitializeResponse:
        body: dict[str, Any] = {
            "amount": amount_minor_units,
            "currency": currency,
            "merchant_reference": merchant_reference,
            "callback_url": callback_url,
            "return_url": return_url,
            "customization": {"title": title[:50], "description": description[:200]},
        }
        customer: dict[str, str] = {}
        if customer_email:
            customer["email"] = customer_email
        if customer_phone:
            customer["phone_number"] = customer_phone
        if customer:
            body["customer"] = customer

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    f"{self._base_url}/v2/payments/hosted",
                    json=body,
                    headers=self._headers(idempotency_key=merchant_reference),
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        payload = _parse_json(response)
        if response.status_code >= 400 or payload.get("status") != "success":
            raise ChapaApiError(f"Chapa initialize failed: {payload.get('message', response.text)}")

        data = payload.get("data", {})
        checkout_url = data.get("checkout_url")
        if not checkout_url:
            raise ChapaApiError("Chapa initialize response is missing checkout_url")

        chapa_reference = checkout_url.rstrip("/").rsplit("/", 1)[-1]
        return ChapaInitializeResponse(
            checkout_url=checkout_url, chapa_reference=chapa_reference, raw=payload
        )

    async def get_payment_methods(self) -> list[ChapaPaymentMethod]:
        """GET /v2/payments/methods — docs.chapa.global/docs/v2/integrations/payment-methods.
        Callers must check `can_process_direct_charge` (and the ETB limits) before ever
        offering a method for direct charge; the slug list itself isn't hardcoded anywhere in
        this codebase for exactly that reason — Chapa can add/remove methods independently."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.get(
                    f"{self._base_url}/v2/payments/methods", headers=self._headers()
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        payload = _parse_json(response)
        if response.status_code >= 400 or payload.get("status") != "success":
            raise ChapaApiError(
                f"Chapa payment-methods lookup failed: {payload.get('message', response.text)}"
            )

        methods: list[ChapaPaymentMethod] = []
        for item in payload.get("data", []):
            etb = (item.get("supported_currencies") or {}).get("ETB") or {}
            countries = etb.get("countries") or {}
            et_limits = countries.get("ET") or {}
            methods.append(
                ChapaPaymentMethod(
                    slug=item["slug"],
                    name=item.get("name", item["slug"]),
                    is_mobile_money=bool(item.get("is_mobile_money", False)),
                    can_process_direct_charge=bool(item.get("can_process_direct_charge", False)),
                    min_amount_minor_units=et_limits.get("min_amount", etb.get("default_min")),
                    max_amount_minor_units=et_limits.get("max_amount", etb.get("default_max")),
                )
            )
        return methods

    async def initiate_direct_charge(
        self,
        *,
        payment_method: str,
        amount_minor_units: int,
        currency: str,
        customer_phone: str,
        merchant_reference: str,
        customer_email: str | None,
        callback_url: str,
        return_url: str,
        idempotency_key: str,
    ) -> ChapaDirectChargeInitResponse:
        """POST /v2/payments/direct — docs.chapa.global/docs/v2/direct-charge/initiate-payment.
        `merchant_reference` is capped at 20 characters by Chapa (unlike the hosted-checkout
        endpoint), so callers must pass something short — never the full internal reference."""
        body: dict[str, Any] = {
            "payment_method": payment_method,
            "amount": amount_minor_units,
            "currency": currency,
            "merchant_reference": merchant_reference,
            "callback_url": callback_url,
            "return_url": return_url,
            "customer": {"phone_number": customer_phone},
        }
        if customer_email:
            body["customer"]["email"] = customer_email

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    f"{self._base_url}/v2/payments/direct",
                    json=body,
                    headers=self._headers(idempotency_key=idempotency_key),
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        payload = _parse_json(response)
        if response.status_code >= 400 or payload.get("status") != "success":
            raise ChapaApiError(
                f"Chapa direct charge failed: {payload.get('message', response.text)}"
            )

        data = payload.get("data", {})
        chapa_reference = data.get("chapa_reference")
        if not chapa_reference:
            raise ChapaApiError("Chapa direct charge response is missing chapa_reference")

        return ChapaDirectChargeInitResponse(
            chapa_reference=chapa_reference,
            auth_type=data.get("auth_type", ""),
            payment_status=data.get("payment_status", "PENDING"),
            expires_at=data.get("expires_at"),
            raw=payload,
        )

    async def validate_direct_charge(
        self, *, chapa_reference: str, payment_method: str, otp: str | None
    ) -> ChapaVerifyResponse:
        """POST /v2/payments/direct/validate —
        docs.chapa.global/docs/v2/direct-charge/authorize-payment. For a USSD-style method,
        call this with no `otp` to poll whether the customer has approved the prompt yet; for
        an OTP-style method, call it once with the code they were sent. Returns the same shape
        `verify_transaction` does, so both ultimately settle through the exact same
        apply-the-result logic (payments/service.py)."""
        body: dict[str, Any] = {"reference": chapa_reference, "payment_method": payment_method}
        if otp:
            body["otp"] = otp

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(
                    f"{self._base_url}/v2/payments/direct/validate",
                    json=body,
                    headers=self._headers(),
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        return _parse_verify_response(response)

    async def verify_transaction(self, payment_reference: str) -> ChapaVerifyResponse:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.get(
                    f"{self._base_url}/v2/payments/{payment_reference}/verify",
                    headers=self._headers(),
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        return _parse_verify_response(response)

    def verify_transaction_sync(self, payment_reference: str) -> ChapaVerifyResponse:
        """Sync counterpart used only by the Celery reconciliation task (workers/tasks),
        which runs on a sync session and has no event loop of its own to await into
        (docs/architecture.md §3) — reconciliation only ever re-verifies, never initializes,
        so this is the one Chapa operation that needs a sync path at all."""
        with httpx.Client(timeout=self._timeout) as client:
            try:
                response = client.get(
                    f"{self._base_url}/v2/payments/{payment_reference}/verify",
                    headers=self._headers(),
                )
            except httpx.HTTPError as exc:
                raise ChapaApiError(f"Unable to reach Chapa: {exc}") from exc

        return _parse_verify_response(response)


def _parse_json(response: httpx.Response) -> dict[str, Any]:
    try:
        parsed: dict[str, Any] = response.json()
    except ValueError as exc:
        raise ChapaApiError("Chapa returned a non-JSON response") from exc
    return parsed


def _parse_verify_response(response: httpx.Response) -> ChapaVerifyResponse:
    payload = _parse_json(response)
    if response.status_code >= 400 or payload.get("status") != "success":
        raise ChapaApiError(f"Chapa verify failed: {payload.get('message', response.text)}")

    data = payload.get("data", {})
    return ChapaVerifyResponse(
        status=data.get("status", "UNKNOWN"),
        amount_minor_units=int(data.get("amount", 0)),
        currency=data.get("currency", ""),
        merchant_reference=data.get("merchant_reference", ""),
        chapa_reference=data.get("chapa_reference", ""),
        raw=payload,
    )
