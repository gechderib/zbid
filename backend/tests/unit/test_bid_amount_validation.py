from __future__ import annotations

from decimal import Decimal

import pytest

from app.core.exceptions import ValidationAppError
from app.modules.auctions.models import AuctionRuleSnapshot
from app.modules.bidding.service import _validate_amount


def _snapshot(precision: int = 2) -> AuctionRuleSnapshot:
    return AuctionRuleSnapshot(
        min_bid=Decimal("1.00"),
        max_bid=Decimal("1000.00"),
        bid_increment=Decimal("0.01"),
        bid_precision=precision,
        no_winner_policy="LOWEST_OVERALL_BID",
        tie_breaking_policy="EARLIEST_SUBMISSION",
    )


@pytest.mark.parametrize("amount", ["4.56", "4.00", "123.89", "1.00", "4", "4.5", "123", "1.03"])
def test_accepts_any_amount_with_at_most_two_decimal_places(amount: str):
    """Bids aren't required to be whole-ETB or a fixed-precision multiple of anything —
    "4", "4.5" and "1.03" are all valid, as long as there are at most 2 decimal places."""
    assert _validate_amount(Decimal(amount), _snapshot(precision=2)) == Decimal(amount)


@pytest.mark.parametrize("amount", ["4.567", "123.891"])
def test_rejects_amounts_with_more_than_the_allowed_decimal_places(amount: str):
    with pytest.raises(ValidationAppError, match="at most 2 decimal place"):
        _validate_amount(Decimal(amount), _snapshot(precision=2))


def test_rejects_amount_outside_range_even_with_correct_precision():
    with pytest.raises(ValidationAppError, match="between"):
        _validate_amount(Decimal("0.50"), _snapshot(precision=2))


def test_whole_number_precision_zero_rejects_any_decimal_point():
    snapshot = _snapshot(precision=0)
    assert _validate_amount(Decimal("5"), snapshot) == Decimal("5")
    with pytest.raises(ValidationAppError, match="at most 0 decimal place"):
        _validate_amount(Decimal("5.1"), snapshot)
