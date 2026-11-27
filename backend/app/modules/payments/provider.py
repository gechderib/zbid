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
