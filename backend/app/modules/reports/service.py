"""Read-only aggregate reporting — deliberately has no repository.py: every query here is a
one-off aggregate built for this exact summary, never reused for an entity's own CRUD
lifecycle, which is what the repository layer in every other module exists to share.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auctions.models import Auction, AuctionParticipant, AuctionResult
from app.modules.payments.models import Payment
from app.modules.reports.schemas import RecentCompletedAuction, ReportsSummary
from app.modules.users.models import Role, User, UserRole


async def get_reports_summary(session: AsyncSession) -> ReportsSummary:
    auctions_by_status = {
        status: count
        for status, count in (
            await session.execute(select(Auction.status, func.count()).group_by(Auction.status))
        ).all()
    }
    users_by_status = {
        status: count
        for status, count in (
            await session.execute(select(User.status, func.count()).group_by(User.status))
        ).all()
    }
    users_by_role = {
        role_name: count
        for role_name, count in (
            await session.execute(
                select(Role.name, func.count())
                .select_from(UserRole)
                .join(Role, Role.id == UserRole.role_id)
                .group_by(Role.name)
            )
        ).all()
    }
    payments_by_status = {
        status: count
        for status, count in (
            await session.execute(select(Payment.status, func.count()).group_by(Payment.status))
        ).all()
    }

    total_revenue = (
        await session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "SUCCESS")
        )
    ).scalar_one()
    total_refunded = (
        await session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "REFUNDED")
        )
    ).scalar_one()

    participant_count_subq = (
        select(func.count())
        .select_from(AuctionParticipant)
        .where(
            AuctionParticipant.auction_id == Auction.id,
            AuctionParticipant.status == "ELIGIBLE",
        )
        .correlate(Auction)
        .scalar_subquery()
    )
    recent_rows = (
        await session.execute(
            select(
                Auction.id,
                Auction.title,
                AuctionResult.winning_amount,
                participant_count_subq,
                AuctionResult.settled_at,
            )
            .join(AuctionResult, AuctionResult.auction_id == Auction.id)
            .where(Auction.status == "COMPLETED")
            .order_by(AuctionResult.settled_at.desc())
            .limit(10)
        )
    ).all()

    return ReportsSummary(
        total_auctions=sum(auctions_by_status.values()),
        auctions_by_status=auctions_by_status,
        total_users=sum(users_by_status.values()),
        users_by_status=users_by_status,
        users_by_role=users_by_role,
        payments_by_status=payments_by_status,
        total_revenue=Decimal(total_revenue),
        total_refunded=Decimal(total_refunded),
        recent_completed_auctions=[
            RecentCompletedAuction(
                id=auction_id,
                title=title,
                winning_amount=winning_amount,
                participant_count=participant_count,
                settled_at=settled_at,
            )
            for auction_id, title, winning_amount, participant_count, settled_at in recent_rows
        ],
    )
