from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class RecentCompletedAuction(BaseModel):
    id: uuid.UUID
    title: str
    winning_amount: Decimal | None
    participant_count: int
    settled_at: datetime


class ReportsSummary(BaseModel):
    total_auctions: int
    auctions_by_status: dict[str, int]
    total_users: int
    users_by_status: dict[str, int]
    users_by_role: dict[str, int]
    payments_by_status: dict[str, int]
    total_revenue: Decimal
    total_refunded: Decimal
    recent_completed_auctions: list[RecentCompletedAuction]
