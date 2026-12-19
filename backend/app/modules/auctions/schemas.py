from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Absolute hard ceiling (DoS protection on the request body itself) — the real, admin-editable
# limit (usually lower) is enforced at request time in auctions/service.py::submit_bid_batch
# against `settings/models.py::AppSettings.max_bids_per_batch`.
_MAX_BIDS_PER_BATCH_HARD_CEILING = 200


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
    # Populated only for COMPLETED auctions, so the Draws page's "Past Draws" tab can show the
    # winning amount without a per-item results fetch.
    winning_amount: Decimal | None = None
    # First image (lowest `position`), for the card; the detail view carries all of them.
    image_url: str | None = None
    # Active bids placed so far. The count is public; the amounts are not.
    bid_count: int = 0


class ParticipationStatus(BaseModel):
    is_participant: bool
    # How many ACTIVE bids this user already has on this auction — replaces the old boolean
    # (`has_active_bid`) now that more than one is normal, and lets the frontend show how much
    # of `rules.max_bids_per_user` is left.
    active_bid_count: int = 0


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
    # Only meaningful when `i_am_the_winner` — the winner's own prize-claim payment status
    # ("CREATED"/"PENDING"/"PROCESSING" = unpaid, "SUCCESS" = claimed, "EXPIRED"/"FAILED"/
    # "CANCELLED" = missed or failed), or None if there's nothing to claim (no winner, or not you).
    claim_payment_status: str | None = None
    claim_deadline: datetime | None = None


class AuctionCreateRequest(BaseModel):
    title: str = Field(max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    prize_estimated_value: Decimal | None = None
    # A service fee is mandatory on every auction — there is no free-entry path (every bid,
    # not just the first, is paid for; see JoinAuctionRequest below).
    participation_fee: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    opens_at: datetime
    closes_at: datetime

    min_bid: Decimal = Field(ge=0)
    max_bid: Decimal
    bid_increment: Decimal = Field(gt=0)
    bid_precision: int = Field(ge=0, le=4)
    max_bids_per_user: int = Field(default=100, ge=1)
    allow_multiple_bids: bool = True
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


class BidBatchRequest(BaseModel):
    """Every bid costs its own service fee — there is no free bid and no separate "join"
    step. Submitting N amounts here pays for and places N bids in one checkout.

    Omit `payment_method` for the old hosted-checkout redirect; set it (to a slug from
    `GET /payments/methods`) for an in-app direct charge instead, which also requires `phone`.
    """

    amounts: list[Decimal] = Field(min_length=1, max_length=_MAX_BIDS_PER_BATCH_HARD_CEILING)
    payment_method: str | None = None
    phone: str | None = None

    @model_validator(mode="after")
    def _validate_amounts(self) -> BidBatchRequest:
        if len(set(self.amounts)) != len(self.amounts):
            raise ValueError("Each bid in a batch must be a different amount")
        if self.payment_method is not None and not self.phone:
            raise ValueError("Phone is required for a direct charge")
        return self


class BidBatchResponse(BaseModel):
    bid_count: int
    service_fee: Decimal
    total_amount: Decimal
    currency: str
    internal_reference: str
    # Hosted checkout: redirect here. Direct charge: no redirect — `checkout_url` is None and
    # `direct_charge_auth_type` says whether to poll (USSD) or prompt for an OTP, via
    # POST /payments/{internal_reference}/validate.
    checkout_url: str | None = None
    direct_charge_auth_type: str | None = None


class ClaimPaymentResponse(BaseModel):
    checkout_url: str
    amount: Decimal
    currency: str
    expires_at: datetime


# ---- Admin ----


class AdminAuctionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    status: str
    participation_fee: Decimal
    currency: str
    opens_at: datetime
    closes_at: datetime
    created_at: datetime
    # Unlike the public list, this includes DRAFT auctions, so an admin can see everything
    # that's been created, not just what's visible to customers.
    participant_count: int


class AdminAuctionListResponse(BaseModel):
    items: list[AdminAuctionListItem]
    total: int


class AdminBidRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    amount: Decimal
    status: str
    submitted_at: datetime


class AdminParticipantRead(BaseModel):
    user_id: uuid.UUID
    phone: str | None
    email: str | None
    status: str
    joined_at: datetime
    bids: list[AdminBidRead]


class AdminAuctionResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    policy_applied: str
    winning_bid_id: uuid.UUID | None
    winning_amount: Decimal | None
    qualifying_bid_count: int
    total_bid_count: int
    settled_at: datetime


class AdminAuctionDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    title: str
    description: str | None
    status: str
    participation_fee: Decimal
    currency: str
    prize_estimated_value: Decimal | None
    opens_at: datetime
    closes_at: datetime
    created_at: datetime
    rules: RuleSnapshotRead | None
    result: AdminAuctionResultRead | None
    participants: list[AdminParticipantRead]
