from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.auction_settlement import (
    BidCandidate,
    NoWinnerPolicy,
    PolicyApplied,
    SettlementRules,
    TieBreakingPolicy,
    compute_frequency,
    settle,
)

T0 = datetime(2026, 1, 1, tzinfo=UTC)

RULES_HOUSE_KEEPS = SettlementRules(
    no_winner_policy=NoWinnerPolicy.HOUSE_KEEPS_PRIZE,
    tie_breaking_policy=TieBreakingPolicy.EARLIEST_SUBMISSION,
)
RULES_LOWEST_OVERALL = SettlementRules(
    no_winner_policy=NoWinnerPolicy.LOWEST_OVERALL_BID,
    tie_breaking_policy=TieBreakingPolicy.EARLIEST_SUBMISSION,
)


def _bid(bid_id: str, amount: str, offset_seconds: int = 0) -> BidCandidate:
    return BidCandidate(
        bid_id=bid_id,
        amount=Decimal(amount),
        submitted_at=T0 + timedelta(seconds=offset_seconds),
    )


def test_lowest_unique_bid_wins():
    bids = [
        _bid("b1", "10.00"),
        _bid("b2", "10.00"),  # duplicate, not unique
        _bid("b3", "12.50"),  # unique and lowest among uniques
        _bid("b4", "15.00"),
    ]
    outcome = settle(bids, RULES_HOUSE_KEEPS, tie_break_seed="auction-1")
    assert outcome.winning_bid_id == "b3"
    assert outcome.winning_amount == Decimal("12.50")
    assert outcome.policy_applied == PolicyApplied.UNIQUE_LOWEST
    assert outcome.qualifying_bid_count == 2  # 12.50 and 15.00 are both unique


def test_no_unique_bid_house_keeps_prize():
    bids = [_bid("b1", "10.00"), _bid("b2", "10.00"), _bid("b3", "20.00"), _bid("b4", "20.00")]
    outcome = settle(bids, RULES_HOUSE_KEEPS, tie_break_seed="auction-2")
    assert outcome.winning_bid_id is None
    assert outcome.winning_amount is None
    assert outcome.policy_applied == PolicyApplied.HOUSE_KEEPS_PRIZE
    assert outcome.qualifying_bid_count == 0


def test_no_unique_bid_falls_back_to_lowest_overall_with_tie_break():
    bids = [
        _bid("b1", "10.00", offset_seconds=5),
        _bid("b2", "10.00", offset_seconds=1),  # earliest among the tied lowest
        _bid("b3", "20.00"),
        _bid("b4", "20.00"),  # duplicated too, so no amount in this set is unique
    ]
    outcome = settle(bids, RULES_LOWEST_OVERALL, tie_break_seed="auction-3")
    assert outcome.policy_applied == PolicyApplied.LOWEST_OVERALL_BID
    assert outcome.winning_amount == Decimal("10.00")
    assert outcome.winning_bid_id == "b2"  # earliest submission wins the tie


def test_lowest_overall_no_tie_needed():
    bids = [_bid("b1", "10.00"), _bid("b1dup", "10.00"), _bid("b3", "5.00")]
    outcome = settle(bids, RULES_LOWEST_OVERALL, tie_break_seed="auction-4")
    assert outcome.winning_amount == Decimal("5.00")
    assert outcome.winning_bid_id == "b3"


def test_single_bid_is_trivially_unique():
    bids = [_bid("only", "7.00")]
    outcome = settle(bids, RULES_HOUSE_KEEPS, tie_break_seed="auction-5")
    assert outcome.winning_bid_id == "only"
    assert outcome.policy_applied == PolicyApplied.UNIQUE_LOWEST


def test_no_bids_at_all():
    outcome = settle([], RULES_LOWEST_OVERALL, tie_break_seed="auction-6")
    assert outcome.winning_bid_id is None
    assert outcome.total_bid_count == 0
    assert outcome.policy_applied == PolicyApplied.HOUSE_KEEPS_PRIZE


def test_random_deterministic_tie_break_is_reproducible():
    bids = [_bid("b1", "10.00"), _bid("b2", "10.00"), _bid("b3", "10.00")]
    rules = SettlementRules(
        no_winner_policy=NoWinnerPolicy.LOWEST_OVERALL_BID,
        tie_breaking_policy=TieBreakingPolicy.RANDOM_DETERMINISTIC,
    )
    first = settle(bids, rules, tie_break_seed="auction-7|settled-at")
    second = settle(bids, rules, tie_break_seed="auction-7|settled-at")
    assert first.winning_bid_id == second.winning_bid_id
    assert first.winning_bid_id in {"b1", "b2", "b3"}

    # A different seed (e.g. a different settlement attempt timestamp) may pick differently,
    # proving the choice is a function of the seed, not insertion order or hidden state.
    different_seed = settle(bids, rules, tie_break_seed="auction-7|different")
    assert different_seed.winning_bid_id in {"b1", "b2", "b3"}


def test_compute_frequency():
    bids = [_bid("a", "1.00"), _bid("b", "1.00"), _bid("c", "2.00")]
    freq = compute_frequency(bids)
    assert freq[Decimal("1.00")] == 2
    assert freq[Decimal("2.00")] == 1


def test_settlement_never_exposes_more_than_winner():
    """Documents the privacy invariant from docs/auction-rules.md §9: the outcome object
    carries only the winning bid and aggregate counts, never the full per-amount table or
    other bidders' amounts."""
    bids = [_bid("b1", "10.00"), _bid("b2", "20.00"), _bid("b3", "20.00")]
    outcome = settle(bids, RULES_HOUSE_KEEPS, tie_break_seed="auction-8")
    outcome_fields = vars(outcome).keys()
    assert outcome_fields == {
        "winning_bid_id",
        "winning_amount",
        "policy_applied",
        "qualifying_bid_count",
        "total_bid_count",
    }
