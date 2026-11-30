"""The provider-agnostic payment interface — docs/payment-flow.md §1.

`modules/auctions`/`modules/bidding` never import a concrete provider or
`integrations/chapa` directly; they only ever see `PaymentService`'s public interface (see
service.py), which in turn depends on this Protocol. Adding a second provider later means
writing one new class here, never touching auction/bidding code.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class InitializeResult:
    checkout_url: str
    provider_reference: str


@dataclass(frozen=True)
class VerifyResult:
    is_successful: bool
    provider_status: str
    amount: Decimal
    currency: str
    merchant_reference: str
    provider_reference: str


@dataclass(frozen=True)
class PaymentMethod:
    slug: str
    name: str


@dataclass(frozen=True)
class DirectChargeResult:
    """`auth_type` tells the caller what to do next — a USSD-style method needs the customer
    to approve a prompt on their own phone (poll `validate_direct_charge` with no OTP); an
    OTP-style method needs the code they were sent passed to `validate_direct_charge` once.
    Never a final result on its own — only `validate_direct_charge`'s `VerifyResult` is."""

    provider_reference: str
    auth_type: str


class PaymentProvider(Protocol):
    async def initialize(
        self,
        *,
        amount: Decimal,
        currency: str,
        merchant_reference: str,
        customer_email: str | None,
        customer_phone: str | None,
        callback_url: str,
        return_url: str,
        title: str,
        description: str,
    ) -> InitializeResult: ...

    async def verify(self, merchant_reference: str) -> VerifyResult: ...

    async def list_direct_charge_methods(self) -> list[PaymentMethod]:
        """Only methods actually usable right now: direct-charge-capable and enabled for ETB
        in Ethiopia — never a hardcoded list, since the provider can add/remove/disable these
        independently of a deploy here."""
        ...

    async def initiate_direct_charge(
        self,
        *,
        payment_method: str,
        amount: Decimal,
        currency: str,
        customer_phone: str,
        customer_email: str | None,
        merchant_reference: str,
        callback_url: str,
        return_url: str,
        idempotency_key: str,
    ) -> DirectChargeResult: ...

    async def validate_direct_charge(
        self, *, provider_reference: str, payment_method: str, otp: str | None
    ) -> VerifyResult: ...
