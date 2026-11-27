from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from app.core.exceptions import UnauthorizedError
from app.modules.telegram.service import validate_init_data

BOT_TOKEN = "123456:TEST-bot-token-not-real"


def _build_init_data(
    *, bot_token: str = BOT_TOKEN, auth_date: int | None = None, tamper: bool = False
) -> str:
    user = {"id": 987654321, "first_name": "Abebe", "username": "abebe_t"}
    fields = {
        "query_id": "AAFake",
        "user": json.dumps(user, separators=(",", ":")),
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    if tamper:
        computed_hash = "0" * 64

    fields["hash"] = computed_hash
    return urlencode(fields)


def test_accepts_validly_signed_init_data():
    init_data = _build_init_data()
    identity = validate_init_data(init_data, bot_token=BOT_TOKEN, max_age_seconds=300)
    assert identity.telegram_user_id == 987654321
    assert identity.username == "abebe_t"


def test_rejects_tampered_signature():
    init_data = _build_init_data(tamper=True)
    with pytest.raises(UnauthorizedError, match="signature is invalid"):
        validate_init_data(init_data, bot_token=BOT_TOKEN, max_age_seconds=300)


def test_rejects_wrong_bot_token():
    init_data = _build_init_data(bot_token=BOT_TOKEN)
    with pytest.raises(UnauthorizedError, match="signature is invalid"):
        validate_init_data(init_data, bot_token="999:a-different-bot-token", max_age_seconds=300)


def test_rejects_expired_auth_date():
    init_data = _build_init_data(auth_date=int(time.time()) - 10_000)
    with pytest.raises(UnauthorizedError, match="expired"):
        validate_init_data(init_data, bot_token=BOT_TOKEN, max_age_seconds=300)


def test_never_trusts_init_data_unsafe_shaped_payload():
    """A payload with no `hash` at all (what initDataUnsafe looks like) must be rejected."""
    with pytest.raises(UnauthorizedError, match="missing its signature"):
        validate_init_data(
            urlencode({"user": json.dumps({"id": 1}), "auth_date": str(int(time.time()))}),
            bot_token=BOT_TOKEN,
            max_age_seconds=300,
        )
