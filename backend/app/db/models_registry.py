"""Imports every module's SQLAlchemy models so Base.metadata is complete for Alembic
autogenerate. Import this module (not any single `modules.*.models`) wherever the full
metadata is needed. Add the import as each module gains a `models.py`.
"""

from __future__ import annotations

from app.db.base import Base
from app.modules.admin import models as admin_models  # noqa: F401
from app.modules.auctions import models as auctions_models  # noqa: F401
from app.modules.bidding import models as bidding_models  # noqa: F401
from app.modules.notifications import models as notifications_models  # noqa: F401
from app.modules.payments import models as payments_models  # noqa: F401
from app.modules.settings import models as settings_models  # noqa: F401
from app.modules.telegram import models as telegram_models  # noqa: F401
from app.modules.users import models as users_models  # noqa: F401

__all__ = ["Base"]
