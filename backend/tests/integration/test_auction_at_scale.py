"""Load/correctness test: 100 real bids (through the real HTTP API, real payment
confirmation, real settlement) on one auction, with a deliberate tie at the bottom so "lowest
unique bid" actually has to skip the tied amount rather than trivially picking the global
minimum. Verifies the engine doesn't glitch at volume: no bid lost, no double-count, correct
winner, and the admin endpoints built this session reflect it all correctly too.
"""

from __future__ import annotations

from decimal import Decimal

from app.workers.tasks.auction_lifecycle import (
    close_due_auctions,
    open_due_auctions,
    settle_auction,
)

from .helpers import (
    auth_header,
    create_and_publish_auction,
    pay_for_bids,
    register_and_login,
    register_and_login_with_mfa,
)

# 3 users tie at 5.00 (disqualified — not unique), 1 user alone at 5.01 (the real answer), and
# 96 more users each at their own distinct amount above it (unique, but not the lowest) —
# 100 bids total, 97 of them "qualifying" (unique), lowest-unique = 5.01.
_TIED_AMOUNT = "5.00"
_TIED_BID_COUNT = 3
_WINNING_AMOUNT = "5.01"
_FILLER_COUNT = 96
_FILLER_AMOUNTS = [f"{Decimal('5.02') + Decimal('0.01') * i:.2f}" for i in range(_FILLER_COUNT)]
assert len(set(_FILLER_AMOUNTS)) == _FILLER_COUNT  # sanity: the filler amounts are all distinct


async def test_one_hundred_bids_settle_to_the_correct_lowest_unique_winner(client, fake_provider):
    admin_token, _ = await register_and_login(client, role="AUCTION_MANAGER")
    auction_id = await create_and_publish_auction(
        client,
        admin_token,
        fee="5.00",
        min_bid="1.00",
        max_bid="200.00",
    )
    open_due_auctions()

    all_amounts = [_TIED_AMOUNT] * _TIED_BID_COUNT + [_WINNING_AMOUNT] + _FILLER_AMOUNTS
    assert len(all_amounts) == 100

    winner_user_id = None
    winner_token = None
    for amount in all_amounts:
        token, user_id = await register_and_login(client)
        await pay_for_bids(client, token, auction_id, [amount], fake_provider)
        if amount == _WINNING_AMOUNT:
            winner_user_id = user_id
            winner_token = token

    # No bid lost or duplicated along the way.
    detail_before_close = await client.get(f"/api/v1/auctions/{auction_id}")
    assert detail_before_close.json()["participant_count"] == 100

    closed = close_due_auctions()
    assert closed >= 1
    settle_auction(auction_id)

    results = (await client.get(f"/api/v1/auctions/{auction_id}/results")).json()
    assert results["policy_applied"] == "UNIQUE_LOWEST"
    assert results["total_bid_count"] == 100
    assert results["qualifying_bid_count"] == 1 + _FILLER_COUNT  # the tied 5.00s are excluded
    assert Decimal(results["winning_amount"]) == Decimal(_WINNING_AMOUNT)

    # Settlement is idempotent even at this volume — re-running must not change anything.
    settle_auction(auction_id)
    results_again = (await client.get(f"/api/v1/auctions/{auction_id}/results")).json()
    assert results_again == results

    final_status = await client.get(f"/api/v1/auctions/{auction_id}")
    assert final_status.json()["status"] == "COMPLETED"

    # The admin detail endpoint (this session's own work) agrees, down to which exact bid won.
    super_admin_token, _ = await register_and_login_with_mfa(client, role="SUPER_ADMIN")
    admin_detail = (
        await client.get(
            f"/api/v1/admin/auctions/{auction_id}", headers=auth_header(super_admin_token)
        )
    ).json()
    assert len(admin_detail["participants"]) == 100
    assert sum(len(p["bids"]) for p in admin_detail["participants"]) == 100

    winner_participant = next(
        p for p in admin_detail["participants"] if p["user_id"] == str(winner_user_id)
    )
    winner_bid = winner_participant["bids"][0]
    assert Decimal(winner_bid["amount"]) == Decimal(_WINNING_AMOUNT)
    assert winner_bid["id"] == admin_detail["result"]["winning_bid_id"]

    tied_participants = [
        p
        for p in admin_detail["participants"]
        if any(Decimal(b["amount"]) == Decimal(_TIED_AMOUNT) for b in p["bids"])
    ]
    assert len(tied_participants) == _TIED_BID_COUNT

    # The winner can actually claim — the whole flow works end to end, not just settlement math.
    claim_resp = await client.post(
        f"/api/v1/auctions/{auction_id}/claim", headers=auth_header(winner_token)
    )
    assert claim_resp.status_code == 200, claim_resp.text
    assert Decimal(claim_resp.json()["amount"]) == Decimal(_WINNING_AMOUNT)
