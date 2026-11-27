"""FastAPI dependency that resolves the active PaymentProvider.

Routers and services depend on this — never on `ChapaPaymentProvider` directly — so tests can
swap in a fake provider via `app.dependency_overrides`, and so a second provider can be added
later purely by changing this one function (docs/payment-flow.md §1).
"""

from __future__ import annotations

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.modules.payments.chapa_provider import ChapaPaymentProvider
from app.modules.payments.provider import PaymentProvider


def get_payment_provider(settings: Settings = Depends(get_settings)) -> PaymentProvider:
    return ChapaPaymentProvider(settings)
