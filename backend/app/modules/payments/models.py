"""Payments, their event log, webhook dedup, and the immutable financial ledger —
docs/database.md, docs/payment-flow.md.

`payment_events.raw_payload` must only ever contain secret-redacted data — callers write to
it through `record_payment_event` (service.py), never by constructing the model directly, so
the redaction step can't be skipped.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin

PAYMENT_STATUSES = (
    "CREATED",
    "PENDING",
    "PROCESSING",
    "SUCCESS",
    "FAILED",
    "CANCELLED",
    "EXPIRED",
    "REFUND_PENDING",
    "REFUNDED",
)


class Payment(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "payments"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    purpose: Mapped[str] = mapped_column(String(40), nullable=False)
    purpose_ref_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="CREATED", nullable=False)
    internal_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(20), default="CHAPA", nullable=False)
    provider_reference: Mapped[str | None] = mapped_column(String(100), nullable=True)
    checkout_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    initiated_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    expires_at: Mapped[datetime] = mapped_column(nullable=False)
    # Only set for purpose="BID_FEE": the bid amounts this payment covers, as decimal strings
    # (never float) — placed as real Bid rows only once this payment is confirmed (service.py
    # `_grant_bid_fee`). Every bid costs its own service fee, so there is no "free" bid path;
    # this is how a batch of N bids paid for in one checkout gets created atomically on success.
    pending_bid_amounts: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    # Direct-charge-only fields (null for a hosted-checkout payment, i.e. one with
    # `checkout_url` set). `payment_method` is the Chapa wallet slug ("telebirr", "mpesa", ...)
    # — required again on every `validate_direct_charge` call, so it has to be persisted, not
    # just used once at initiate time. `direct_charge_auth_type` ("USSD" vs OTP-style) tells
    # the frontend whether to poll or prompt for a code.
    payment_method: Mapped[str | None] = mapped_column(String(30), nullable=True)
    direct_charge_auth_type: Mapped[str | None] = mapped_column(String(20), nullable=True)


class PaymentEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "payment_events"

    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)


class WebhookEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "webhook_events"

    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    signature_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    received_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(nullable=True)


class FinancialLedgerEntry(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "financial_ledger_entries"

    entry_type: Mapped[str] = mapped_column(String(40), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id"), nullable=True
    )
    reference_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reference_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
