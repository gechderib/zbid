"""Minimal Telegram Bot API client — just the handful of calls the bot flow needs
(docs: core.telegram.org/bots/api). Never imports `app.modules.telegram` (that module's
`initData` validation is the Mini-App side; this is the bot side) — kept separate so a bad
bot-API response can never be confused with a failed `initData` signature check.
"""

from __future__ import annotations

from typing import Any

import httpx


class TelegramApiError(Exception):
    pass


class TelegramBotClient:
    def __init__(self, *, bot_token: str, timeout: float = 15.0) -> None:
        self._base_url = f"https://api.telegram.org/bot{bot_token}"
        self._timeout = timeout

    async def _post(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(f"{self._base_url}/{method}", json=payload)
            except httpx.HTTPError as exc:
                raise TelegramApiError(f"Unable to reach Telegram: {exc}") from exc

        try:
            data: dict[str, Any] = response.json()
        except ValueError as exc:
            raise TelegramApiError("Telegram returned a non-JSON response") from exc

        if not data.get("ok"):
            raise TelegramApiError(f"Telegram API error: {data.get('description', data)}")
        result: dict[str, Any] = data["result"]
        return result

    async def send_message(
        self,
        *,
        chat_id: int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        await self._post("sendMessage", payload)

    async def set_webhook(self, *, url: str, secret_token: str) -> None:
        await self._post("setWebhook", {"url": url, "secret_token": secret_token})

    async def set_chat_menu_button(self, *, web_app_url: str, text: str = "Open zbid") -> None:
        """No `chat_id` — this sets the *default* menu button for every chat with the bot,
        which is what makes the Mini App reachable without the user ever typing a command."""
        await self._post(
            "setChatMenuButton",
            {"menu_button": {"type": "web_app", "text": text, "web_app": {"url": web_app_url}}},
        )


def contact_share_keyboard(button_text: str = "\U0001f4f1 Share phone number") -> dict[str, Any]:
    """A ReplyKeyboardMarkup with one `request_contact` button — tapping it makes Telegram
    itself send the user's real phone number back to the bot (as a `contact` message), no
    typing required and nothing the user could get wrong."""
    return {
        "keyboard": [[{"text": button_text, "request_contact": True}]],
        "resize_keyboard": True,
        "one_time_keyboard": True,
    }


def open_app_keyboard(web_app_url: str, button_text: str = "Open zbid") -> dict[str, Any]:
    return {"inline_keyboard": [[{"text": button_text, "web_app": {"url": web_app_url}}]]}
