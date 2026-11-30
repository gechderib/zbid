"""Bot-side update handling — the chat the user actually talks to before the Mini App ever
opens. Distinct from service.py, which only ever validates `initData` once already inside the
Mini App; this module is what makes /start do something and is what links a Telegram account
to a real phone number in the first place, via Telegram's own contact-share UI (never a typed
phone number, so it can't be mistyped or spoofed as someone else's).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.phone import is_valid_ethiopian_phone, normalize_ethiopian_phone
from app.integrations.telegram.client import (
    TelegramApiError,
    TelegramBotClient,
    contact_share_keyboard,
    open_app_keyboard,
)
from app.modules.telegram.models import TelegramAccount
from app.modules.users import repository as users_repo

logger = get_logger(__name__)

_WELCOME_TEXT = (
    "Welcome to zbid! Tap the button below to share your phone number — "
    "we'll use it to log you in, or create your account automatically."
)
_LINKED_TEXT = "You're all set — tap below to open zbid."
_ALREADY_LINKED_TO_OTHER_TEXT = (
    "That phone number is already linked to a different Telegram account. "
    "Please contact support if this looks wrong."
)
_NOT_YOUR_CONTACT_TEXT = "Please share your own phone number using the button provided."
_UNSUPPORTED_PHONE_TEXT = (
    "zbid currently only supports Ethiopian phone numbers (e.g. 0911234567). "
    "Please share a number in that format."
)


async def _get_telegram_account(
    session: AsyncSession, telegram_user_id: int
) -> TelegramAccount | None:
    stmt = select(TelegramAccount).where(TelegramAccount.telegram_user_id == telegram_user_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def handle_update(
    session: AsyncSession, *, settings: Settings, update: dict[str, Any]
) -> None:
    """Entry point for every Telegram webhook delivery. Deliberately never raises — an
    unrecognized or malformed update is just ignored, and a failure to reach Telegram's own
    API (e.g. the user blocked the bot) is logged rather than surfaced as a 500, since
    Telegram retries a webhook call that doesn't return 200, and a retry can't fix either case.
    """
    try:
        await _dispatch(session, settings=settings, update=update)
    except TelegramApiError as exc:
        logger.warning("telegram.bot_send_failed", error=str(exc))


async def _dispatch(
    session: AsyncSession, *, settings: Settings, update: dict[str, Any]
) -> None:
    message = update.get("message")
    if not isinstance(message, dict):
        return  # callback_query, edited_message, etc. — nothing else is handled yet

    chat = message.get("chat") or {}
    from_user = message.get("from") or {}
    chat_id = chat.get("id")
    telegram_user_id = from_user.get("id")
    if chat_id is None or telegram_user_id is None:
        return

    client = TelegramBotClient(bot_token=settings.telegram_bot_token)

    contact = message.get("contact")
    if isinstance(contact, dict):
        await _handle_contact(
            session,
            client,
            settings=settings,
            chat_id=chat_id,
            telegram_user_id=telegram_user_id,
            telegram_username=from_user.get("username"),
            contact=contact,
        )
        return

    text = (message.get("text") or "").strip()
    if text.startswith("/start"):
        existing = await _get_telegram_account(session, telegram_user_id)
        if existing is not None:
            await client.send_message(
                chat_id=chat_id, text=_LINKED_TEXT, reply_markup=open_app_keyboard(settings.app_url)
            )
            return
        await client.send_message(
            chat_id=chat_id, text=_WELCOME_TEXT, reply_markup=contact_share_keyboard()
        )


async def _handle_contact(
    session: AsyncSession,
    client: TelegramBotClient,
    *,
    settings: Settings,
    chat_id: int,
    telegram_user_id: int,
    telegram_username: str | None,
    contact: dict[str, Any],
) -> None:
    contact_user_id = contact.get("user_id")
    if contact_user_id is not None and contact_user_id != telegram_user_id:
        # Telegram lets a user share ANY contact from their address book, not just their own —
        # never trust a shared contact's phone number for login unless it's confirmed to be
        # the sender's own.
        await client.send_message(chat_id=chat_id, text=_NOT_YOUR_CONTACT_TEXT)
        return

    phone = normalize_ethiopian_phone(str(contact.get("phone_number", "")))
    if not is_valid_ethiopian_phone(phone):
        await client.send_message(chat_id=chat_id, text=_UNSUPPORTED_PHONE_TEXT)
        return

    existing_link = await _get_telegram_account(session, telegram_user_id)
    if existing_link is None:
        user = await users_repo.get_user_by_phone(session, phone)
        if user is None:
            user = await users_repo.create_user(
                session, email=None, phone=phone, password_hash=None, status="ACTIVE",
            )
            await session.flush()
        else:
            other_link_for_user = await session.execute(
                select(TelegramAccount).where(TelegramAccount.user_id == user.id)
            )
            if other_link_for_user.scalar_one_or_none() is not None:
                await client.send_message(chat_id=chat_id, text=_ALREADY_LINKED_TO_OTHER_TEXT)
                return

        now = datetime.now(UTC)
        session.add(
            TelegramAccount(
                user_id=user.id,
                telegram_user_id=telegram_user_id,
                telegram_username=telegram_username,
                linked_at=now,
                last_auth_at=now,
            )
        )
        await session.commit()

    await client.send_message(
        chat_id=chat_id, text=_LINKED_TEXT, reply_markup=open_app_keyboard(settings.app_url)
    )
