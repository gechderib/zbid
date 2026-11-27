from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BidCreateRequest(BaseModel):
    amount: Decimal = Field(gt=0)


class BidRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    auction_id: uuid.UUID
    amount: Decimal
    status: str
    submitted_at: datetime
