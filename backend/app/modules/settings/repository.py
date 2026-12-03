from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import AppSettings


async def get_settings_row(session: AsyncSession) -> AppSettings:
    """There is always exactly one row — created lazily on first read rather than via a seed
    script, so a fresh install never has to remember to run one more thing."""
    existing = (await session.execute(select(AppSettings).limit(1))).scalar_one_or_none()
    if existing is not None:
        return existing

    row = AppSettings()
    session.add(row)
    await session.flush()
    # `updated_at` is server-generated (`server_default=func.now()`) — the brand-new Python
    # object doesn't know its value yet, and `expire_on_commit=False` (app/db/session.py)
    # means nothing refreshes it automatically later. Reading it unrefreshed outside an
    # awaited context (e.g. pydantic serializing the response) crashes with `MissingGreenlet`.
    await session.refresh(row)
    return row
