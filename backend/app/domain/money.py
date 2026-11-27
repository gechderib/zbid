"""Money handling shared across auctions/bidding/payments/finance.

Brief rule: never use floating-point arithmetic for bid amounts or financial calculations
(docs/architecture.md, docs/database.md). All money values in the domain layer are
`Decimal`; this module centralizes the rounding/quantization rules so every module applies
them the same way.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def quantize(amount: Decimal, precision: int) -> Decimal:
    """Round `amount` to exactly `precision` decimal places, half-up, using Decimal only."""
    exponent = Decimal(1).scaleb(-precision)
    return amount.quantize(exponent, rounding=ROUND_HALF_UP)


def is_multiple_of_increment(amount: Decimal, min_bid: Decimal, increment: Decimal) -> bool:
    if increment <= 0:
        return True
    steps = (amount - min_bid) / increment
    return steps == steps.to_integral_value()
