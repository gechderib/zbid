"""Shared helpers for integration tests that need a real registered/logged-in user, an
assigned role, or a quickly-created auction."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.modules.users.models import Role, UserRole


def unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def assign_role(user_id: uuid.UUID, role_name: str) -> None:
    async with AsyncSessionLocal() as session:
        role = (await session.execute(select(Role).where(Role.name == role_name))).scalar_one()
        session.add(UserRole(user_id=user_id, role_id=role.id))
        await session.commit()


async def register_and_login(client, *, role: str | None = None) -> tuple[str, uuid.UUID]:
    email = unique_email()
    password = "correct-horse-battery-staple"
    register_resp = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    assert register_resp.status_code == 201, register_resp.text
    user_id = uuid.UUID(register_resp.json()["id"])
    if role:
        await assign_role(user_id, role)

    login_resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_resp.status_code == 200, login_resp.text
    return login_resp.json()["access_token"], user_id


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def auction_payload(*, fee: str = "0", min_bid="1.00", max_bid="100.00") -> dict:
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


async def create_and_publish_auction(client, admin_token: str, **payload_overrides) -> str:
    payload = await auction_payload(**payload_overrides)
    create_resp = await client.post(
        "/api/v1/admin/auctions", json=payload, headers=auth_header(admin_token)
    )
    assert create_resp.status_code == 201, create_resp.text
    auction_id = create_resp.json()["id"]
    publish_resp = await client.post(
        f"/api/v1/admin/auctions/{auction_id}/publish", headers=auth_header(admin_token)
    )
    assert publish_resp.status_code == 204
    return auction_id
