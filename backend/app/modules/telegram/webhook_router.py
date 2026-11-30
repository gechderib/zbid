"""POST /api/v1/webhooks/telegram — receives Bot API updates (docs: core.telegram.org/bots/api#update).

Always returns 200 once the secret token checks out, even if the update itself turns out to
be something we don't handle — Telegram retries (with backoff, then gives up) any webhook
call that doesn't return 200, and we never want that for an update we simply don't act on.
"""

from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import UnauthorizedError
from app.db.session import get_db_session
from app.modules.telegram import bot_service

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/telegram", status_code=200, response_model=None)
async def telegram_webhook(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, str]:
    if not settings.telegram_webhook_secret or not hmac.compare_digest(
        x_telegram_bot_api_secret_token or "", settings.telegram_webhook_secret
    ):
        raise UnauthorizedError("Invalid webhook secret token")

    update = await request.json()
    await bot_service.handle_update(session, settings=settings, update=update)
    return {"status": "ok"}
