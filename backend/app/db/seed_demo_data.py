"""Local-development sample data: a handful of live/upcoming/completed auctions with real
bids, so the UI isn't empty on a fresh install.

Deliberately NOT part of the `migrate` Celery/Compose step (docker-compose.yml) or anything
that runs against docs/deployment.md's production path — this is demo content only, and must
never be auto-applied to a real deployment. Run it explicitly:

    docker compose exec backend python -m app.db.seed_demo_data

It's idempotent: it checks for its own fixed demo slugs first and does nothing if they're
already present, so running it twice is safe.

Participant eligibility is set directly (bypassing the real Chapa payment flow) since this is
synthetic data, not a real transaction — never do this outside a seed script.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db import (
    models_registry,  # noqa: F401  (registers every module's tables for FK resolution)
)
from app.db.session import AsyncSessionLocal
from app.modules.auctions.models import (
    Auction,
    AuctionImage,
    AuctionParticipant,
    AuctionResult,
    AuctionRuleSnapshot,
)
from app.modules.bidding.models import Bid
from app.modules.users.models import Role, User, UserProfile, UserRole

logger = get_logger(__name__)

_DEMO_SLUG_PREFIX = "demo-"
_ADMIN_EMAIL = "demo-admin@zbid.et"
_BIDDER_EMAILS = [f"demo-bidder-{i}@zbid.et" for i in range(1, 6)]

# Prize photos shipped with the frontend (frontend/public/static/images), keyed by demo slug.
# `storage_key` is a site path the frontend serves as-is (see auctions.service.image_url_for).
_DEMO_PHOTOS = {
    f"{_DEMO_SLUG_PREFIX}live-1": ("/static/images/iphone.jpg", "iPhone 16 Pro Max in Rose Gold"),
    f"{_DEMO_SLUG_PREFIX}live-2": ("/static/images/samsung.jpg", "Samsung Galaxy S26 Ultra"),
}


async def _ensure_demo_photos(session: AsyncSession) -> int:
    """Gives each demo draw its photo if it has none. Runs even when the demo data already
    exists, so an older database picks the photos up without being reseeded."""
    added = 0
    for slug, (storage_key, alt_text) in _DEMO_PHOTOS.items():
        auction = (
            await session.execute(select(Auction).where(Auction.slug == slug))
        ).scalar_one_or_none()
        if auction is None:
            continue
        has_image = (
            await session.execute(
                select(AuctionImage.id).where(AuctionImage.auction_id == auction.id).limit(1)
            )
        ).first()
        if has_image is not None:
            continue
        session.add(
            AuctionImage(
                auction_id=auction.id, storage_key=storage_key, position=1, alt_text=alt_text
            )
        )
        added += 1
    if added:
        await session.commit()
    return added


async def _get_or_create_user(session: AsyncSession, email: str, *, display_name: str) -> User:
    existing: User | None = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    user = User(email=email, password_hash=None, status="ACTIVE")
    session.add(user)
    await session.flush()
    session.add(UserProfile(user_id=user.id, display_name=display_name))

    customer_role = (
        await session.execute(select(Role).where(Role.name == "CUSTOMER"))
    ).scalar_one_or_none()
    if customer_role is not None:
        session.add(UserRole(user_id=user.id, role_id=customer_role.id))

    return user


async def _grant_role(session: AsyncSession, user: User, role_name: str) -> None:
    role = (await session.execute(select(Role).where(Role.name == role_name))).scalar_one()
    exists = (
        await session.execute(
            select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)
        )
    ).scalar_one_or_none()
    if exists is None:
        session.add(UserRole(user_id=user.id, role_id=role.id))


def _rule_snapshot(
    auction_id: uuid.UUID,
    *,
    min_bid: str,
    max_bid: str,
    increment: str = "0.01",
    precision: int = 2,
) -> AuctionRuleSnapshot:
    return AuctionRuleSnapshot(
        auction_id=auction_id,
        min_bid=Decimal(min_bid),
        max_bid=Decimal(max_bid),
        bid_increment=Decimal(increment),
        bid_precision=precision,
        max_bids_per_user=100,
        allow_multiple_bids=True,
        allow_bid_edit=False,
        allow_bid_cancel=False,
        auto_extend_seconds=0,
        no_winner_policy="LOWEST_OVERALL_BID",
        tie_breaking_policy="EARLIEST_SUBMISSION",
        fee_refundable_on_no_win=False,
        winner_claim_deadline_hours=72,
    )


async def _add_participant_with_bid(
    session: AsyncSession, auction_id: uuid.UUID, user: User, amount: str, *, offset_seconds: int = 0
) -> Bid:
    participant = AuctionParticipant(
        auction_id=auction_id, user_id=user.id, status="ELIGIBLE", joined_at=datetime.now(UTC)
    )
    session.add(participant)
    await session.flush()

    bid = Bid(
        auction_id=auction_id,
        participant_id=participant.id,
        amount=Decimal(amount),
        submitted_at=datetime.now(UTC) + timedelta(seconds=offset_seconds),
    )
    session.add(bid)
    await session.flush()
    return bid


async def seed_demo_data() -> None:
    async with AsyncSessionLocal() as session:
        already_seeded = (
            await session.execute(
                select(Auction).where(Auction.slug == f"{_DEMO_SLUG_PREFIX}live-1")
            )
        ).scalar_one_or_none()
        if already_seeded is not None:
            photos = await _ensure_demo_photos(session)
            logger.info("demo_data.already_seeded", photos_added=photos)
            return

        admin = await _get_or_create_user(session, _ADMIN_EMAIL, display_name="Demo Admin")
        await _grant_role(session, admin, "AUCTION_MANAGER")
        bidders = [
            await _get_or_create_user(session, email, display_name=f"Demo Bidder {i + 1}")
            for i, email in enumerate(_BIDDER_EMAILS)
        ]
        await session.flush()

        now = datetime.now(UTC)

        # ---- Live now (OPEN) ----
        live_specs = [
            (
                "iPhone 16 Pro Max - Rose Gold",
                "50.00",
                "150.00",
                "5000.00",
                "Brand new, sealed in box, with full manufacturer warranty.",
            ),
            (
                "Samsung Galaxy S26 Ultra 256GB",
                "15.00",
                "30.00",
                "800.00",
                "Brand new, sealed in box, with full manufacturer warranty.",
            ),
        ]
        for i, (title, fee, prize_value, max_bid, description) in enumerate(live_specs):
            auction = Auction(
                slug=f"{_DEMO_SLUG_PREFIX}live-{i + 1}",
                title=title,
                description=description,
                prize_estimated_value=Decimal(prize_value),
                status="OPEN",
                participation_fee=Decimal(fee),
                currency="ETB",
                opens_at=now - timedelta(hours=3),
                closes_at=now + timedelta(days=2),
                created_by=admin.id,
            )
            session.add(auction)
            await session.flush()
            session.add(_rule_snapshot(auction.id, min_bid="1.00", max_bid=max_bid))
            await session.flush()
            for j, bidder in enumerate(bidders[:3]):
                await _add_participant_with_bid(
                    session, auction.id, bidder, str(Decimal("5.00") + j * 3), offset_seconds=j
                )

        # ---- Upcoming (SCHEDULED) ----
        upcoming_specs = [
            (
                "Home Theater Sound System",
                "25.00",
                "1200.00",
                "100.00",
                "A full surround-sound home theater setup, delivered and installed.",
            ),
            (
                "Compact City Car",
                "100.00",
                "15000.00",
                "500.00",
                "A fuel-efficient compact car, registered and ready to drive away.",
            ),
        ]
        for i, (title, fee, prize_value, max_bid, description) in enumerate(upcoming_specs):
            auction = Auction(
                slug=f"{_DEMO_SLUG_PREFIX}upcoming-{i + 1}",
                title=title,
                description=description,
                prize_estimated_value=Decimal(prize_value),
                status="SCHEDULED",
                participation_fee=Decimal(fee),
                currency="ETB",
                opens_at=now + timedelta(days=1 + i),
                closes_at=now + timedelta(days=4 + i),
                created_by=admin.id,
            )
            session.add(auction)
            await session.flush()
            session.add(_rule_snapshot(auction.id, min_bid="1.00", max_bid=max_bid))

        # ---- Completed, with a settled result ----
        completed_specs = [
            (
                "Noise-Cancelling Headphones",
                "10.00",
                "350.00",
                "50.00",
                "Premium over-ear headphones with active noise cancellation.",
            ),
            (
                "Premium Laptop Bundle",
                "75.00",
                "4000.00",
                "200.00",
                "A high-performance laptop bundled with a carry case and accessories.",
            ),
        ]
        for i, (title, fee, prize_value, max_bid, description) in enumerate(completed_specs):
            auction = Auction(
                slug=f"{_DEMO_SLUG_PREFIX}completed-{i + 1}",
                title=title,
                description=description,
                prize_estimated_value=Decimal(prize_value),
                status="COMPLETED",
                participation_fee=Decimal(fee),
                currency="ETB",
                opens_at=now - timedelta(days=5),
                closes_at=now - timedelta(days=2),
                created_by=admin.id,
            )
            session.add(auction)
            await session.flush()
            session.add(_rule_snapshot(auction.id, min_bid="1.00", max_bid=max_bid))
            await session.flush()

            # Two bidders tie at 12.00 (not unique), one alone at 18.00 (unique and lowest).
            amounts = ["12.00", "12.00", "18.00"]
            bids = [
                await _add_participant_with_bid(session, auction.id, bidders[j], amount, offset_seconds=j)
                for j, amount in enumerate(amounts)
            ]
            winning_bid = bids[2]
            session.add(
                AuctionResult(
                    auction_id=auction.id,
                    winning_bid_id=winning_bid.id,
                    winning_amount=winning_bid.amount,
                    qualifying_bid_count=1,
                    total_bid_count=len(bids),
                    policy_applied="UNIQUE_LOWEST",
                    settled_at=now - timedelta(days=2),
                )
            )

        await session.commit()
        await _ensure_demo_photos(session)

    logger.info(
        "demo_data.seeded",
        live=len(live_specs),
        upcoming=len(upcoming_specs),
        completed=len(completed_specs),
    )


if __name__ == "__main__":
    asyncio.run(seed_demo_data())
