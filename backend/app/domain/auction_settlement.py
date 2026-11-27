"""Pure settlement algorithm — docs/auction-rules.md §5-7.

Deliberately has zero dependency on SQLAlchemy/the database: settlement must be a pure
function of (bids, rule snapshot) so it is reproducible and auditable (docs/auction-rules.md
§5 — "settlement is a pure function of bids + the rule snapshot"), and so it can be unit
tested exhaustively (no-winner scenarios, ties, single-bidder auctions) without a DB.
The caller (modules/auctions/service.py or the Celery task) is responsible for loading the
eligible ACTIVE bids and persisting the result transactionally.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum


class NoWinnerPolicy(StrEnum):
    HOUSE_KEEPS_PRIZE = "HOUSE_KEEPS_PRIZE"
    LOWEST_OVERALL_BID = "LOWEST_OVERALL_BID"


class TieBreakingPolicy(StrEnum):
    EARLIEST_SUBMISSION = "EARLIEST_SUBMISSION"
    RANDOM_DETERMINISTIC = "RANDOM_DETERMINISTIC"


class PolicyApplied(StrEnum):
    UNIQUE_LOWEST = "UNIQUE_LOWEST"
    HOUSE_KEEPS_PRIZE = "HOUSE_KEEPS_PRIZE"
    LOWEST_OVERALL_BID = "LOWEST_OVERALL_BID"


@dataclass(frozen=True)
class BidCandidate:
    bid_id: str
    amount: Decimal
    submitted_at: datetime


@dataclass(frozen=True)
class SettlementRules:
    no_winner_policy: NoWinnerPolicy
    tie_breaking_policy: TieBreakingPolicy


@dataclass(frozen=True)
class SettlementOutcome:
    winning_bid_id: str | None
    winning_amount: Decimal | None
    policy_applied: PolicyApplied
    qualifying_bid_count: int
    total_bid_count: int


def compute_frequency(bids: list[BidCandidate]) -> dict[Decimal, int]:
    frequency: dict[Decimal, int] = {}
    for bid in bids:
        frequency[bid.amount] = frequency.get(bid.amount, 0) + 1
    return frequency


def _tie_break(candidates: list[BidCandidate], policy: TieBreakingPolicy, seed: str) -> BidCandidate:
    if len(candidates) == 1:
        return candidates[0]

    if policy == TieBreakingPolicy.EARLIEST_SUBMISSION:
        return min(candidates, key=lambda b: (b.submitted_at, b.bid_id))

    # RANDOM_DETERMINISTIC: deterministic from immutable inputs alone (docs/auction-rules.md
    # §7), so the choice is reproducible from stored data without needing to persist a
    # separate "random seed" value — it's derivable from the auction/settlement identifiers
    # and the sorted candidate bid IDs, which are already stored.
    sorted_ids = sorted(c.bid_id for c in candidates)
    digest_input = seed + "|" + "|".join(sorted_ids)
    digest = hashlib.sha256(digest_input.encode("utf-8")).hexdigest()
    index = int(digest, 16) % len(sorted_ids)
    chosen_id = sorted_ids[index]
    return next(c for c in candidates if c.bid_id == chosen_id)


def settle(
    bids: list[BidCandidate], rules: SettlementRules, *, tie_break_seed: str
) -> SettlementOutcome:
    """Computes the winner for one auction's closed bid set. Never mutates/reads anything
    outside its arguments — see module docstring."""
    total_bid_count = len(bids)
    frequency = compute_frequency(bids)
    unique_amounts = sorted(amount for amount, count in frequency.items() if count == 1)

    if unique_amounts:
        winning_amount = unique_amounts[0]
        candidates = [b for b in bids if b.amount == winning_amount]
        # By definition of "unique", there is exactly one — no tie-break needed/possible.
        winner = candidates[0]
        return SettlementOutcome(
            winning_bid_id=winner.bid_id,
            winning_amount=winning_amount,
            policy_applied=PolicyApplied.UNIQUE_LOWEST,
            qualifying_bid_count=len(unique_amounts),
            total_bid_count=total_bid_count,
        )

    if not bids:
        return SettlementOutcome(
            winning_bid_id=None,
            winning_amount=None,
            policy_applied=PolicyApplied.HOUSE_KEEPS_PRIZE,
            qualifying_bid_count=0,
            total_bid_count=0,
        )

    if rules.no_winner_policy == NoWinnerPolicy.HOUSE_KEEPS_PRIZE:
        return SettlementOutcome(
            winning_bid_id=None,
            winning_amount=None,
            policy_applied=PolicyApplied.HOUSE_KEEPS_PRIZE,
            qualifying_bid_count=0,
            total_bid_count=total_bid_count,
        )

    # LOWEST_OVERALL_BID fallback
    winning_amount = min(b.amount for b in bids)
    candidates = [b for b in bids if b.amount == winning_amount]
    winner = _tie_break(candidates, rules.tie_breaking_policy, tie_break_seed)
    return SettlementOutcome(
        winning_bid_id=winner.bid_id,
        winning_amount=winning_amount,
        policy_applied=PolicyApplied.LOWEST_OVERALL_BID,
        qualifying_bid_count=0,
        total_bid_count=total_bid_count,
    )
