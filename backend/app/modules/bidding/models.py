"""Bids and their immutable revision history — docs/database.md.

The active-bid-count race (docs/auction-rules.md §4) is guarded by a `SELECT ... FOR UPDATE`
lock on the participant row (`bidding/service.py::_place_bid`), not a DB unique index — a
unique index can express "at most one", which is wrong once `allow_multiple_bids = true`
allows several simultaneously-active bids per participant, up to `max_bids_per_user`.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class Bid(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "bids"

    auction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auctions.id"), nullable=False
    )
    participant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("auction_participants.id"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    # Server time, never client-supplied (docs/auction-rules.md §4) — the DB's own clock sets
    # this via server_default, independent of whatever the app's `datetime.now()` says.
    submitted_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)


Index("ix_bids_auction_id_amount", Bid.auction_id, Bid.amount)
Index("ix_bids_participant_id_status", Bid.participant_id, Bid.status)


class BidHistory(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "bid_history"

    bid_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bids.id"), nullable=False
    )
    previous_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    new_amount: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
