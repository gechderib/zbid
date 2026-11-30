"""Phone number normalization for anything sent to a third party that expects E.164-ish
digits (currently: Chapa's `customer.phone_number`) — never for display, storage, or login,
which all keep the user's own local-format input (docs/auction-rules.md has no opinion on
phone format; this is purely a payments-integration concern).

Real bug this fixes: Chapa rejected every Ethiopian local-format number (e.g. "0911234567")
with "phone number is not valid for country code 251", because we were passing it through
unchanged — Chapa wants the country code, not the local leading zero.
"""

from __future__ import annotations

import re

_NON_DIGITS = re.compile(r"[^\d]")


def to_chapa_phone(phone: str) -> str:
    """Best-effort normalization to the digits-only, country-code-prefixed form Chapa expects
    for Ethiopian numbers: "0911234567" / "+251911234567" / "251 91 123 4567" all become
    "251911234567". Anything that doesn't look like an Ethiopian local or already-prefixed
    number is returned digits-only, unchanged otherwise — Chapa's own validation is still the
    final word, this just stops the single most common case from failing outright.
    """
    digits = _NON_DIGITS.sub("", phone)
    if digits.startswith("251"):
        return digits
    if digits.startswith("0"):
        return "251" + digits[1:]
    return digits
