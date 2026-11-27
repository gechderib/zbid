"""End-to-end auction lifecycle: create -> publish -> open -> join -> bid -> close ->
settle -> results, exercised through the real HTTP API plus the Celery task functions called
directly (bypassing the broker — see workers/tasks/auction_lifecycle.py)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.modules.users.models import Role, UserRole
from app.workers.tasks.auction_lifecycle import (
    close_due_auctions,
    open_due_auctions,
    settle_auction,
)


def _unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def _assign_role(user_id: uuid.UUID, role_name: str) -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == role_name))).scalar_one()
        session.add(UserRole(user_id=user_id, role_id=role.id))
        await session.commit()


async def _register_and_login(client, *, role: str | None = None) -> tuple[str, uuid.UUID]:
    email = _unique_email()
    password = "correct-horse-battery-staple"
    register_resp = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    assert register_resp.status_code == 201, register_resp.text
    user_id = uuid.UUID(register_resp.json()["id"])
    if role:
        await _assign_role(user_id, role)

    login_resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_resp.status_code == 200, login_resp.text
    return login_resp.json()["access_token"], user_id


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _create_auction_payload(*, fee: str = "0", min_bid="1.00", max_bid="100.00") -> dict:
    now = datetime.now(UTC)
    return {
        "title": f"Test Prize {uuid.uuid4().hex[:6]}",
        "participation_fee": fee,
        "currency": "ETB",
        "opens_at": (now - timedelta(minutes=10)).isoformat(),
        "closes_at": (now - timedelta(minutes=5)).isoformat(),
        "min_bid": min_bid,
        "max_bid": max_bid,
        "bid_increment": "1.00",
        "bid_precision": 2,
        "no_winner_policy": "LOWEST_OVERALL_BID",
        "tie_breaking_policy": "EARLIEST_SUBMISSION",
    }


async def test_full_lowest_unique_bid_auction_lifecycle(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")

    create_resp = await client.post(
        "/api/v1/admin/auctions",
        json=await _create_auction_payload(),
        headers=_auth(admin_token),
    )
    assert create_resp.status_code == 201, create_resp.text
    auction_id = create_resp.json()["id"]

    publish_resp = await client.post(
        f"/api/v1/admin/auctions/{auction_id}/publish", headers=_auth(admin_token)
    )
    assert publish_resp.status_code == 204

    # Public listing must not show a DRAFT auction, but must show SCHEDULED ones.
    listing = await client.get("/api/v1/auctions")
    assert any(a["id"] == auction_id for a in listing.json())

    opened = open_due_auctions()
    assert opened >= 1

    detail_resp = await client.get(f"/api/v1/auctions/{auction_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["status"] == "OPEN"

    # Three bidders: two tie at 10.00 (not unique), one alone at 15.00 (unique and lowest).
    amounts = ["10.00", "10.00", "15.00"]
    winner_token = None
    loser_token = None
    for amount in amounts:
        token, _user_id = await _register_and_login(client)
        join_resp = await client.post(
            f"/api/v1/auctions/{auction_id}/join", headers=_auth(token)
        )
        assert join_resp.status_code == 200, join_resp.text
        assert join_resp.json()["status"] == "ELIGIBLE"  # free auction grants eligibility immediately
        assert join_resp.json()["payment_required"] is False

        bid_resp = await client.post(
            f"/api/v1/auctions/{auction_id}/bids",
            json={"amount": amount},
            headers=_auth(token),
        )
        assert bid_resp.status_code == 201, bid_resp.text
        if amount == "15.00":
            winner_token = token
        else:
            loser_token = token

    closed = close_due_auctions()
    assert closed >= 1

    settle_auction(auction_id)

    results_resp = await client.get(f"/api/v1/auctions/{auction_id}/results")
    assert results_resp.status_code == 200, results_resp.text
    results = results_resp.json()
    assert results["policy_applied"] == "UNIQUE_LOWEST"
    assert Decimal(results["winning_amount"]) == Decimal("15.00")
    assert results["qualifying_bid_count"] == 1
    assert results["total_bid_count"] == 3

    winner_view = await client.get(
        f"/api/v1/auctions/{auction_id}/results", headers=_auth(winner_token)
    )
    assert winner_view.json()["i_am_the_winner"] is True
    loser_view = await client.get(
        f"/api/v1/auctions/{auction_id}/results", headers=_auth(loser_token)
    )
    assert loser_view.json()["i_am_the_winner"] is False

    # Settlement must be idempotent: calling it again must not change the result or crash.
    settle_auction(auction_id)
    results_resp_again = await client.get(f"/api/v1/auctions/{auction_id}/results")
    assert results_resp_again.json() == results

    final_detail = await client.get(f"/api/v1/auctions/{auction_id}")
    assert final_detail.json()["status"] == "COMPLETED"


async def test_bid_validation_rejects_out_of_range_and_wrong_precision(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions",
        json=await _create_auction_payload(min_bid="5.00", max_bid="50.00"),
        headers=_auth(admin_token),
    )
    auction_id = create_resp.json()["id"]
    await client.post(f"/api/v1/admin/auctions/{auction_id}/publish", headers=_auth(admin_token))
    open_due_auctions()

    token, _ = await _register_and_login(client)
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=_auth(token))

    too_low = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "1.00"}, headers=_auth(token)
    )
    assert too_low.status_code == 422

    too_many_decimals = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.001"}, headers=_auth(token)
    )
    assert too_many_decimals.status_code == 422

    not_on_increment = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "5.50"}, headers=_auth(token)
    )
    assert not_on_increment.status_code == 422

    valid = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "6.00"}, headers=_auth(token)
    )
    assert valid.status_code == 201


async def test_duplicate_active_bid_rejected_when_edit_not_allowed(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await _create_auction_payload(), headers=_auth(admin_token)
    )
    auction_id = create_resp.json()["id"]
    await client.post(f"/api/v1/admin/auctions/{auction_id}/publish", headers=_auth(admin_token))
    open_due_auctions()

    token, _ = await _register_and_login(client)
    await client.post(f"/api/v1/auctions/{auction_id}/join", headers=_auth(token))

    first = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.00"}, headers=_auth(token)
    )
    assert first.status_code == 201

    second = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "20.00"}, headers=_auth(token)
    )
    assert second.status_code == 409


async def test_cannot_bid_without_joining(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await _create_auction_payload(), headers=_auth(admin_token)
    )
    auction_id = create_resp.json()["id"]
    await client.post(f"/api/v1/admin/auctions/{auction_id}/publish", headers=_auth(admin_token))
    open_due_auctions()

    token, _ = await _register_and_login(client)
    resp = await client.post(
        f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.00"}, headers=_auth(token)
    )
    assert resp.status_code == 403


async def test_no_unique_bid_house_keeps_prize_end_to_end(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")
    payload = await _create_auction_payload()
    payload["no_winner_policy"] = "HOUSE_KEEPS_PRIZE"
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=payload, headers=_auth(admin_token)
    )
    auction_id = create_resp.json()["id"]
    await client.post(f"/api/v1/admin/auctions/{auction_id}/publish", headers=_auth(admin_token))
    open_due_auctions()

    for _ in range(2):
        token, _ = await _register_and_login(client)
        await client.post(f"/api/v1/auctions/{auction_id}/join", headers=_auth(token))
        await client.post(
            f"/api/v1/auctions/{auction_id}/bids", json={"amount": "10.00"}, headers=_auth(token)
        )

    close_due_auctions()
    settle_auction(auction_id)

    results = (await client.get(f"/api/v1/auctions/{auction_id}/results")).json()
    assert results["policy_applied"] == "HOUSE_KEEPS_PRIZE"
    assert results["winning_amount"] is None


async def test_draft_auction_is_not_publicly_visible(client):
    admin_token, _ = await _register_and_login(client, role="AUCTION_MANAGER")
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=await _create_auction_payload(), headers=_auth(admin_token)
    )
    auction_id = create_resp.json()["id"]

    detail_resp = await client.get(f"/api/v1/auctions/{auction_id}")
    assert detail_resp.status_code == 404

    listing = await client.get("/api/v1/auctions")
    assert all(a["id"] != auction_id for a in listing.json())


async def test_non_auction_manager_cannot_create_auction(client):
    token, _ = await _register_and_login(client)  # plain CUSTOMER
    resp = await client.post(
        "/api/v1/admin/auctions", json=await _create_auction_payload(), headers=_auth(token)
    )
    assert resp.status_code == 403
