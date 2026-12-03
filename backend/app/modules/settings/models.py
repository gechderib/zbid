"""Site-wide application settings — a singleton row (there is always exactly one),
deliberately not a key/value table, since every field here is a specific, typed knob with its
own real effect elsewhere in the codebase (see repository.py's `get_settings_row` for how the
singleton is enforced).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class AppSettings(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "app_settings"

    # Enforced in `auctions/service.py::submit_bid_batch` — the request schema itself only
    # caps this at a generous hard ceiling (DoS protection), this is the real, live limit.
    max_bids_per_batch: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    # Shown as a dismissible-for-the-session banner on every customer-facing page
    # (frontend `MainLayout`) when true — informational only, never blocks any action.
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    maintenance_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
