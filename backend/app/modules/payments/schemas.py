from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    internal_reference: str
    purpose: str
    purpose_ref_id: str | None
    amount: Decimal
    currency: str
    status: str
    checkout_url: str | None
    initiated_at: datetime
    completed_at: datetime | None
    expires_at: datetime
