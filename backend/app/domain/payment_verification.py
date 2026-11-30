"""Pure decision logic for "given a payment's current state and what the provider's verify
endpoint just said, what should happen" — docs/payment-flow.md §5.

Shared by the async request-path service (modules/payments/service.py) and the sync Celery
reconciliation task (workers/tasks/payment_reconciliation.py) so the two codepaths can never
disagree about what a given verification result means. Each caller is responsible for
actually applying the decision (DB writes) using whichever session type it owns — this
module only decides, never persists.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

_TERMINAL_PROVIDER_STATUS_MAP = {"FAILED": "FAILED", "CANCELLED": "CANCELLED"}


@dataclass(frozen=True)
class VerificationOutcome:
    new_status: str
    # True exactly on a payment's first confirmed success — the caller dispatches on
    # `payment.purpose` to run the right grant logic (bid fee vs. prize claim); this field
    # itself doesn't know or care which.
    grant_participation: bool
    event_type: str


def decide(
    *,
    current_status: str,
    payment_amount: Decimal,
    payment_currency: str,
    payment_internal_reference: str,
    provider_is_successful: bool,
    provider_status: str,
    provider_amount: Decimal,
    provider_currency: str,
    provider_merchant_reference: str,
) -> VerificationOutcome:
    if provider_merchant_reference != payment_internal_reference:
        return VerificationOutcome(
            new_status=current_status, grant_participation=False, event_type="REFERENCE_MISMATCH"
        )

    if provider_is_successful:
        if provider_amount != payment_amount or provider_currency != payment_currency:
            return VerificationOutcome(
                new_status=current_status, grant_participation=False, event_type="AMOUNT_MISMATCH"
            )
        return VerificationOutcome(
            new_status="SUCCESS", grant_participation=True, event_type="STATE_CHANGED"
        )

    new_status = _TERMINAL_PROVIDER_STATUS_MAP.get(provider_status, "PROCESSING")
    if new_status == current_status:
        return VerificationOutcome(
            new_status=current_status, grant_participation=False, event_type="NO_CHANGE"
        )
    return VerificationOutcome(
        new_status=new_status, grant_participation=False, event_type="STATE_CHANGED"
    )
