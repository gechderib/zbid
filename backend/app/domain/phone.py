"""Phone number normalization to the digits-only, country-code-prefixed form used both for
anything sent to Chapa (`customer.phone_number`) and for matching a Telegram-shared contact
against our own stored "251XXXXXXXXX" format (modules/telegram/service.py) — never for
display, which keeps whatever the user's own input looked like.

Real bug this originally fixed: Chapa rejected every Ethiopian local-format number (e.g.
"0911234567") with "phone number is not valid for country code 251", because we were passing
it through unchanged — Chapa wants the country code, not the local leading zero.
"""

from __future__ import annotations

import re

_NON_DIGITS = re.compile(r"[^\d]")
# The one format we ever store or accept: country code 251 + a 9-digit subscriber number
# starting with 9 (standard mobile) or 7 (the newer range) — e.g. "251911234567".
_VALID_PHONE_RE = re.compile(r"^251[79]\d{8}$")


def is_valid_ethiopian_phone(phone: str) -> bool:
    return bool(_VALID_PHONE_RE.fullmatch(phone))


_BARE_SUBSCRIBER_RE = re.compile(r"^[79]\d{8}$")


def normalize_ethiopian_phone(phone: str) -> str:
    """Best-effort normalization to the digits-only, country-code-prefixed form both Chapa and
    our own `users.phone` column expect: "0911234567" / "+251911234567" / "251 91 123 4567" /
    the bare 9-digit subscriber number "911234567" all become "251911234567". Anything that
    doesn't look like an Ethiopian local, bare, or already-prefixed number is returned
    digits-only, unchanged otherwise.
    """
    digits = _NON_DIGITS.sub("", phone)
    if digits.startswith("251"):
        return digits
    if digits.startswith("0"):
        return "251" + digits[1:]
    if _BARE_SUBSCRIBER_RE.fullmatch(digits):
        return "251" + digits
    return digits
