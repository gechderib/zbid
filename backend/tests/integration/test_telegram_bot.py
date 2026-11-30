"""The bot side of Telegram (docs/payment-flow.md has no opinion here — see
modules/telegram/bot_service.py's own docstring): /start, sharing a contact, and the
account-takeover guard against sharing someone *else's* contact.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.integrations.telegram.client import TelegramApiError
from app.modules.telegram import bot_service
from app.modules.telegram.models import TelegramAccount
from app.modules.users.models import User


class FakeTelegramBotClient:
    instances: list["FakeTelegramBotClient"] = []

    def __init__(self, *, bot_token: str, timeout: float = 15.0) -> None:
        self.sent: list[dict] = []
        FakeTelegramBotClient.instances.append(self)

    async def send_message(self, *, chat_id, text, reply_markup=None) -> None:
        self.sent.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})

    async def set_webhook(self, *, url, secret_token) -> None:
        pass

    async def set_chat_menu_button(self, *, web_app_url, text="Open zbid") -> None:
        pass


@pytest.fixture
def fake_telegram(monkeypatch):
    FakeTelegramBotClient.instances.clear()
    monkeypatch.setattr(bot_service, "TelegramBotClient", FakeTelegramBotClient)
    return FakeTelegramBotClient


def _start_update(*, telegram_user_id: int, chat_id: int | None = None) -> dict:
    return {
        "message": {
            "chat": {"id": chat_id if chat_id is not None else telegram_user_id},
            "from": {"id": telegram_user_id, "username": "tester"},
            "text": "/start",
        }
    }


def _contact_update(*, telegram_user_id: int, phone: str, contact_user_id: int | None = None) -> dict:
    return {
        "message": {
            "chat": {"id": telegram_user_id},
            "from": {"id": telegram_user_id, "username": "tester"},
            "contact": {
                "phone_number": phone,
                "user_id": contact_user_id if contact_user_id is not None else telegram_user_id,
            },
        }
    }


async def _get_telegram_account(telegram_user_id: int) -> TelegramAccount | None:
    async with AsyncSessionLocal() as session:
        stmt = select(TelegramAccount).where(TelegramAccount.telegram_user_id == telegram_user_id)
        return (await session.execute(stmt)).scalar_one_or_none()


async def test_start_sends_contact_share_prompt_for_a_new_chat(fake_telegram):
    telegram_user_id = int(uuid.uuid4().int % 10**9)
    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session, settings=get_settings(), update=_start_update(telegram_user_id=telegram_user_id)
        )

    [client] = FakeTelegramBotClient.instances
    assert len(client.sent) == 1
    assert "share your phone number" in client.sent[0]["text"].lower()
    assert client.sent[0]["reply_markup"]["keyboard"][0][0]["request_contact"] is True


async def test_sharing_own_contact_creates_account_and_sends_open_app_button(fake_telegram):
    telegram_user_id = int(uuid.uuid4().int % 10**9)
    phone = f"2519{uuid.uuid4().int % 10**8:08d}"

    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session,
            settings=get_settings(),
            update=_contact_update(telegram_user_id=telegram_user_id, phone=phone),
        )

    account = await _get_telegram_account(telegram_user_id)
    assert account is not None

    async with AsyncSessionLocal() as session:
        user = await session.get(User, account.user_id)
        assert user is not None
        assert user.phone == phone
        assert user.password_hash is None

    [client] = FakeTelegramBotClient.instances
    assert len(client.sent) == 1
    assert "web_app" in client.sent[0]["reply_markup"]["inline_keyboard"][0][0]


async def test_sharing_contact_links_to_an_existing_phone_account_instead_of_duplicating(fake_telegram):
    phone = f"2519{uuid.uuid4().int % 10**8:08d}"
    async with AsyncSessionLocal() as session:
        existing_user = User(phone=phone, password_hash=None, status="ACTIVE")
        session.add(existing_user)
        await session.commit()
        existing_user_id = existing_user.id

    telegram_user_id = int(uuid.uuid4().int % 10**9)
    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session,
            settings=get_settings(),
            update=_contact_update(telegram_user_id=telegram_user_id, phone=phone),
        )

    account = await _get_telegram_account(telegram_user_id)
    assert account is not None
    assert account.user_id == existing_user_id


async def test_sharing_someone_elses_contact_is_rejected(fake_telegram):
    telegram_user_id = int(uuid.uuid4().int % 10**9)
    other_persons_phone = f"2519{uuid.uuid4().int % 10**8:08d}"

    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session,
            settings=get_settings(),
            update=_contact_update(
                telegram_user_id=telegram_user_id,
                phone=other_persons_phone,
                contact_user_id=telegram_user_id + 1,
            ),
        )

    assert await _get_telegram_account(telegram_user_id) is None
    [client] = FakeTelegramBotClient.instances
    assert "share your own phone number" in client.sent[0]["text"].lower()


async def test_non_ethiopian_phone_is_rejected_without_creating_an_account(fake_telegram):
    telegram_user_id = int(uuid.uuid4().int % 10**9)

    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session,
            settings=get_settings(),
            update=_contact_update(telegram_user_id=telegram_user_id, phone="14155552671"),
        )

    assert await _get_telegram_account(telegram_user_id) is None
    [client] = FakeTelegramBotClient.instances
    assert "ethiopian" in client.sent[0]["text"].lower()


async def test_start_for_an_already_linked_chat_sends_open_app_button_directly(fake_telegram):
    telegram_user_id = int(uuid.uuid4().int % 10**9)
    phone = f"2519{uuid.uuid4().int % 10**8:08d}"

    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session,
            settings=get_settings(),
            update=_contact_update(telegram_user_id=telegram_user_id, phone=phone),
        )

    FakeTelegramBotClient.instances.clear()
    async with AsyncSessionLocal() as session:
        await bot_service.handle_update(
            session, settings=get_settings(), update=_start_update(telegram_user_id=telegram_user_id)
        )

    [client] = FakeTelegramBotClient.instances
    assert "web_app" in client.sent[0]["reply_markup"]["inline_keyboard"][0][0]


async def test_a_telegram_send_failure_is_swallowed_not_raised(monkeypatch):
    """Real scenario: the user blocked the bot (or Telegram has a blip) after tapping /start —
    Telegram's own API call fails, and that must never bubble up as an unhandled 500 (which
    would make Telegram retry a webhook delivery that already did everything it could)."""

    class FailingClient(FakeTelegramBotClient):
        async def send_message(self, *, chat_id, text, reply_markup=None) -> None:
            raise TelegramApiError("Forbidden: bot was blocked by the user")

    monkeypatch.setattr(bot_service, "TelegramBotClient", FailingClient)

    telegram_user_id = int(uuid.uuid4().int % 10**9)
    async with AsyncSessionLocal() as session:
        # Must not raise.
        await bot_service.handle_update(
            session, settings=get_settings(), update=_start_update(telegram_user_id=telegram_user_id)
        )


async def test_webhook_rejects_requests_without_the_correct_secret_token(client):
    resp = await client.post(
        "/api/v1/webhooks/telegram",
        json={"message": {"chat": {"id": 1}, "from": {"id": 1}, "text": "/start"}},
        headers={"x-telegram-bot-api-secret-token": "wrong-secret"},
    )
    assert resp.status_code == 401


async def test_webhook_accepts_the_correct_secret_token(client, fake_telegram):
    resp = await client.post(
        "/api/v1/webhooks/telegram",
        json={"message": {"chat": {"id": 1}, "from": {"id": 999999001}, "text": "/start"}},
        headers={"x-telegram-bot-api-secret-token": "test-telegram-webhook-secret"},
    )
    assert resp.status_code == 200, resp.text
