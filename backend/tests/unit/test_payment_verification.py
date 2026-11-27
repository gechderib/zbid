from __future__ import annotations

from decimal import Decimal

from app.domain.payment_verification import decide

REF = "zbid_abc123"


def _decide(**overrides):
    base = dict(
        current_status="PENDING",
        payment_amount=Decimal("50.00"),
        payment_currency="ETB",
        payment_internal_reference=REF,
        provider_is_successful=True,
        provider_status="SUCCESS",
        provider_amount=Decimal("50.00"),
        provider_currency="ETB",
        provider_merchant_reference=REF,
    )
    base.update(overrides)
    return decide(**base)


def test_successful_matching_payment_grants_participation():
    outcome = _decide()
    assert outcome.new_status == "SUCCESS"
    assert outcome.grant_participation is True
    assert outcome.event_type == "STATE_CHANGED"


def test_reference_mismatch_never_credits_regardless_of_success():
    outcome = _decide(provider_merchant_reference="zbid_someone_elses_payment")
    assert outcome.grant_participation is False
    assert outcome.new_status == "PENDING"  # unchanged
    assert outcome.event_type == "REFERENCE_MISMATCH"


def test_amount_mismatch_never_credits():
    outcome = _decide(provider_amount=Decimal("5.00"))
    assert outcome.grant_participation is False
    assert outcome.event_type == "AMOUNT_MISMATCH"


def test_currency_mismatch_never_credits():
    outcome = _decide(provider_currency="USD")
    assert outcome.grant_participation is False
    assert outcome.event_type == "AMOUNT_MISMATCH"


def test_provider_failed_maps_to_failed_status_without_crediting():
    outcome = _decide(provider_is_successful=False, provider_status="FAILED")
    assert outcome.new_status == "FAILED"
    assert outcome.grant_participation is False


def test_provider_cancelled_maps_to_cancelled_status():
    outcome = _decide(provider_is_successful=False, provider_status="CANCELLED")
    assert outcome.new_status == "CANCELLED"


def test_provider_pending_like_statuses_map_to_processing():
    for status in ("PENDING", "AUTH_NEEDED", "INCOMPLETE", "BLOCKED"):
        outcome = _decide(provider_is_successful=False, provider_status=status)
        assert outcome.new_status == "PROCESSING"
        assert outcome.grant_participation is False


def test_no_change_when_status_already_matches():
    outcome = _decide(
        current_status="PROCESSING", provider_is_successful=False, provider_status="PENDING"
    )
    assert outcome.event_type == "NO_CHANGE"
    assert outcome.new_status == "PROCESSING"


def test_already_processing_can_still_transition_to_success():
    outcome = _decide(current_status="PROCESSING")
    assert outcome.new_status == "SUCCESS"
    assert outcome.grant_participation is True
