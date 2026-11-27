from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RuleSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    min_bid: Decimal
    max_bid: Decimal
    bid_increment: Decimal
    bid_precision: int
    max_bids_per_user: int
    allow_multiple_bids: bool
    allow_bid_edit: bool
    allow_bid_cancel: bool
    no_winner_policy: str
    tie_breaking_policy: str
    fee_refundable_on_no_win: bool
    winner_claim_deadline_hours: int


class AuctionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    status: str
    participation_fee: Decimal
    currency: str
    prize_estimated_value: Decimal | None
    opens_at: datetime
    closes_at: datetime


class ParticipationStatus(BaseModel):
    is_participant: bool
    status: str | None = None
    has_active_bid: bool = False


class AuctionDetailRead(AuctionListItem):
    description: str | None
    image_urls: list[str]
    rules: RuleSnapshotRead | None
    participant_count: int
    my_participation: ParticipationStatus


class AuctionResultRead(BaseModel):
    policy_applied: str
    winning_amount: Decimal | None
    qualifying_bid_count: int
    total_bid_count: int
    settled_at: datetime
    i_am_the_winner: bool = False


class AuctionCreateRequest(BaseModel):
    title: str = Field(max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    prize_estimated_value: Decimal | None = None
    participation_fee: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    opens_at: datetime
    closes_at: datetime

    min_bid: Decimal = Field(ge=0)
    max_bid: Decimal
    bid_increment: Decimal = Field(gt=0)
    bid_precision: int = Field(ge=0, le=4)
    max_bids_per_user: int = Field(default=1, ge=1)
    allow_multiple_bids: bool = False
    allow_bid_edit: bool = False
    allow_bid_cancel: bool = False
    auto_extend_seconds: int = Field(default=0, ge=0)
    no_winner_policy: str = "LOWEST_OVERALL_BID"
    tie_breaking_policy: str = "EARLIEST_SUBMISSION"
    fee_refundable_on_no_win: bool = False
    winner_claim_deadline_hours: int = Field(default=72, ge=1)

    @model_validator(mode="after")
    def _validate_ranges(self) -> AuctionCreateRequest:
        if self.closes_at <= self.opens_at:
            raise ValueError("closes_at must be after opens_at")
        if self.max_bid <= self.min_bid:
            raise ValueError("max_bid must be greater than min_bid")
        return self


class JoinAuctionResponse(BaseModel):
    participant_id: uuid.UUID
    status: str
    payment_required: bool
    checkout_url: str | None = None
