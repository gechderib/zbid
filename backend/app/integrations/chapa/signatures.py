"""Chapa v2 webhook signature verification — docs/payment-flow.md §6.

Per Chapa's v2 docs: signature header `x-chapa-signature`, lowercase hex,
`HMAC_SHA256(key=webhook_secret, message=raw_request_body)`, computed over the exact raw
bytes — never a re-serialized/re-parsed version of the body.
"""

from __future__ import annotations

import hashlib
import hmac

SIGNATURE_HEADER = "x-chapa-signature"


def compute_signature(raw_body: bytes, *, webhook_secret: str) -> str:
    return hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, signature: str, *, webhook_secret: str) -> bool:
    expected = compute_signature(raw_body, webhook_secret=webhook_secret)
    return hmac.compare_digest(expected, signature)
