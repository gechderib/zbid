from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class BidRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    auction_id: uuid.UUID
    auction_title: str
    amount: Decimal
    status: str
    submitted_at: datetime
    # The draw this bid belongs to, so the page can show a photo, a countdown and the outcome.
    auction_status: str
    auction_closes_at: datetime
    currency: str
    auction_image_url: str | None = None
    auction_bid_count: int = 0
    # Only once the draw is settled.
    winning_amount: Decimal | None = None
    is_winning: bool = False
