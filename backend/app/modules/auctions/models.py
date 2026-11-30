"""Auction lifecycle, rule snapshot, images, and participation — docs/database.md."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

# Suggested, non-exhaustive — any winner-selection strategy registered in
# app/domain/auction_settlement.py and modules/auctions/service.py.
WINNER_SELECTION_LOWEST_UNIQUE_BID = "LOWEST_UNIQUE_BID"

AUCTION_STATUSES = (
    "DRAFT",
    "SCHEDULED",
    "OPEN",
    "CLOSING",
    "COMPLETED",
    "CANCELLED",
    "POSTPONED",
)


class Auction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "auctions"
    __table_args__ = (CheckConstraint("closes_at > opens_at", name="ck_closes_after_opens"),)

    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    prize_estimated_value: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", nullable=False)
    participation_fee: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    opens_at: Mapped[datetime] = mapped_column(nullable=False)
    closes_at: Mapped[datetime] = mapped_column(nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    rule_snapshot: Mapped[AuctionRuleSnapshot | None] = relationship(
        back_populates="auction", uselist=False, cascade="all, delete-orphan"
    )
    images: Mapped[list[AuctionImage]] = relationship(
        back_populates="auction", cascade="all, delete-orphan", order_by="AuctionImage.position"
    )
    result: Mapped[AuctionResult | None] = relationship(
        back_populates="auction", uselist=False, cascade="all, delete-orphan"
    )


Index("ix_auctions_status_closes_at", Auction.status, Auction.closes_at)


class AuctionRuleSnapshot(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "auction_rule_snapshots"

    auction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auctions.id"), unique=True, nullable=False
    )
    min_bid: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    max_bid: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    bid_increment: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    bid_precision: Mapped[int] = mapped_column(Integer, nullable=False)
    max_bids_per_user: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    allow_multiple_bids: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_bid_edit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_bid_cancel: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_extend_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    no_winner_policy: Mapped[str] = mapped_column(String(30), nullable=False)
    tie_breaking_policy: Mapped[str] = mapped_column(String(30), nullable=False)
    winner_selection_strategy: Mapped[str] = mapped_column(
        String(30), default=WINNER_SELECTION_LOWEST_UNIQUE_BID, nullable=False
    )
    fee_refundable_on_no_win: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    winner_claim_deadline_hours: Mapped[int] = mapped_column(
        Integer, default=72, nullable=False
    )

    auction: Mapped[Auction] = relationship(back_populates="rule_snapshot")


class AuctionImage(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "auction_images"

    auction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auctions.id"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(300), nullable=True)

    auction: Mapped[Auction] = relationship(back_populates="images")


class AuctionParticipant(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "auction_participants"
    __table_args__ = (
        UniqueConstraint("auction_id", "user_id", name="uq_auction_participants_auction_user"),
    )

    auction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auctions.id"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id"), nullable=True
    )
    # Always "ELIGIBLE" — a participant row is only ever created once a bid-fee payment has
    # actually succeeded (modules/payments/service.py `_grant_bid_fee`), so there is no more
    # "PENDING_PAYMENT" state to represent: every bid, including the first, is paid for before
    # it exists.
    status: Mapped[str] = mapped_column(
        String(20), default="ELIGIBLE", nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)


class AuctionResult(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "auction_results"

    auction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auctions.id"), unique=True, nullable=False
    )
    winning_bid_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bids.id"), nullable=True
    )
    winning_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    qualifying_bid_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_bid_count: Mapped[int] = mapped_column(Integer, nullable=False)
    settlement_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), default=uuid.uuid4, nullable=False
    )
    policy_applied: Mapped[str] = mapped_column(String(30), nullable=False)
    settled_at: Mapped[datetime] = mapped_column(nullable=False)

    auction: Mapped[Auction] = relationship(back_populates="result")
