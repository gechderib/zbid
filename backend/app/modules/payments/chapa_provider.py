from __future__ import annotations

from decimal import Decimal

from app.core.config import Settings
from app.integrations.chapa.client import (
    ChapaClient,
    from_chapa_minor_units,
    to_chapa_minor_units,
)
from app.modules.payments.provider import (
    DirectChargeResult,
    InitializeResult,
    PaymentMethod,
    PaymentProvider,
    VerifyResult,
)


class ChapaPaymentProvider(PaymentProvider):
    def __init__(self, settings: Settings) -> None:
        self._client = ChapaClient(
            base_url=settings.chapa_api_base_url, private_key=settings.chapa_private_key
        )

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
    ) -> InitializeResult:
        response = await self._client.initialize_transaction(
            amount_minor_units=to_chapa_minor_units(amount, currency),
            currency=currency,
            merchant_reference=merchant_reference,
            customer_email=customer_email,
            customer_phone=customer_phone,
            callback_url=callback_url,
            return_url=return_url,
            title=title,
            description=description,
        )
        return InitializeResult(
            checkout_url=response.checkout_url, provider_reference=response.chapa_reference
        )

    async def verify(self, merchant_reference: str) -> VerifyResult:
        response = await self._client.verify_transaction(merchant_reference)
        currency = response.currency or "ETB"
        return VerifyResult(
            is_successful=response.status == "SUCCESS",
            provider_status=response.status,
            amount=from_chapa_minor_units(response.amount_minor_units, currency),
            currency=currency,
            merchant_reference=response.merchant_reference,
            provider_reference=response.chapa_reference,
        )

    async def list_direct_charge_methods(self) -> list[PaymentMethod]:
        methods = await self._client.get_payment_methods()
        return [
            PaymentMethod(slug=m.slug, name=m.name)
            for m in methods
            if m.can_process_direct_charge and m.slug != "test"
        ]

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
    ) -> DirectChargeResult:
        response = await self._client.initiate_direct_charge(
            payment_method=payment_method,
            amount_minor_units=to_chapa_minor_units(amount, currency),
            currency=currency,
            customer_phone=customer_phone,
            customer_email=customer_email,
            merchant_reference=merchant_reference,
            callback_url=callback_url,
            return_url=return_url,
            idempotency_key=idempotency_key,
        )
        return DirectChargeResult(
            provider_reference=response.chapa_reference, auth_type=response.auth_type
        )

    async def validate_direct_charge(
        self, *, provider_reference: str, payment_method: str, otp: str | None
    ) -> VerifyResult:
        response = await self._client.validate_direct_charge(
            chapa_reference=provider_reference, payment_method=payment_method, otp=otp
        )
        currency = response.currency or "ETB"
        return VerifyResult(
            is_successful=response.status == "SUCCESS",
            provider_status=response.status,
            amount=from_chapa_minor_units(response.amount_minor_units, currency),
            currency=currency,
            merchant_reference=response.merchant_reference,
            provider_reference=response.chapa_reference,
        )
