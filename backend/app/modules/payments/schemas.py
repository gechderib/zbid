from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    internal_reference: str
    purpose: str
    purpose_ref_id: str | None
    amount: Decimal
    currency: str
    status: str
    checkout_url: str | None
    payment_method: str | None
    direct_charge_auth_type: str | None
    initiated_at: datetime
    completed_at: datetime | None
    expires_at: datetime


class PaymentMethodRead(BaseModel):
    slug: str
    name: str


class ValidatePaymentRequest(BaseModel):
    otp: str | None = None


# ---- Admin ----


class AdminPaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    internal_reference: str
    purpose: str
    purpose_ref_id: str | None
    amount: Decimal
    currency: str
    status: str
    provider: str
    provider_reference: str | None
    checkout_url: str | None
    payment_method: str | None
    direct_charge_auth_type: str | None
    initiated_at: datetime
    completed_at: datetime | None
    expires_at: datetime


class AdminPaymentListResponse(BaseModel):
    items: list[AdminPaymentRead]
    total: int


class PaymentEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_type: str
    raw_payload: dict[str, Any]
    created_at: datetime


class LedgerEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    entry_type: str
    amount: Decimal
    currency: str
    reference_type: str | None
    reference_id: str | None
    created_at: datetime


class AdminPaymentDetailRead(AdminPaymentRead):
    events: list[PaymentEventRead]
    ledger_entries: list[LedgerEntryRead]


class RefundPaymentRequest(BaseModel):
    reason: str | None = None
