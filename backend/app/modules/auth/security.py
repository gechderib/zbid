"""Password hashing, JWT access tokens, refresh token handling, and TOTP secret encryption.

docs/security.md §1: Argon2id for passwords, short-lived JWT access tokens, opaque hashed
refresh tokens (never JWTs), MFA via TOTP with the secret encrypted at rest.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings

_password_hasher = PasswordHasher()

JWT_ALGORITHM = "HS256"


# ---- Passwords ----


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def password_needs_rehash(password_hash: str) -> bool:
    return _password_hasher.check_needs_rehash(password_hash)


# ---- Access tokens (JWT) ----


def create_access_token(
    *,
    settings: Settings,
    user_id: uuid.UUID,
    roles: list[str],
    permissions: list[str],
    mfa_verified: bool,
) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "roles": roles,
        "permissions": permissions,
        "mfa_verified": mfa_verified,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str, *, settings: Settings) -> dict[str, Any]:
    decoded: dict[str, Any] = jwt.decode(token, settings.secret_key, algorithms=[JWT_ALGORITHM])
    return decoded


# ---- Refresh tokens ----
# Opaque, high-entropy, random values — never a JWT, never stored in plaintext. A plain
# SHA-256 hash (not Argon2id) is appropriate here because the input already has 256 bits of
# entropy; Argon2id's slow KDF exists to protect low-entropy secrets like passwords.


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---- TOTP secret encryption at rest ----


def _fernet(settings: Settings) -> Fernet:
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str, *, settings: Settings) -> str:
    return _fernet(settings).encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str, *, settings: Settings) -> str:
    try:
        return _fernet(settings).decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt secret — wrong key or corrupted value") from exc
