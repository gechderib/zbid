"""Bootstrap a privileged account (SUPER_ADMIN by default) — the recommended way to create the
very first admin-capable login, since there is no API for this (an admin can only be created by
another admin, and the first one has to come from somewhere).

Run it with no arguments for an interactive prompt (phone number, then a hidden password
prompt) — this is the recommended way, since the login UI is phone-only right now and an
email-only account (`--email`) can't actually log in through it:

    docker compose exec backend python -m app.db.create_superuser

Or non-interactively, for scripting:

    docker compose exec backend python -m app.db.create_superuser --phone 911234567 --password "..."
    docker compose exec backend python -m app.db.create_superuser --email you@example.com --password "..." --role ADMIN

Requires the RBAC tables to already be seeded (`python -m app.db.seed`) — the role must exist
before it can be granted.

SUPER_ADMIN/ADMIN/FINANCE_MANAGER all require MFA before any permission-gated action succeeds
(app/core/permissions.py MFA_REQUIRED_ROLES) — logging in without it still works, but every
admin action 403s forever. Rather than leave that as a trap, this script enrolls a real working
TOTP secret up front and prints the provisioning URI/secret so it can be scanned into an
authenticator app (Google Authenticator, Authy, 1Password, etc.) before the first login. The
first login still has to complete the MFA challenge (POST /auth/mfa/verify) — that part can't be
skipped, by design.

Idempotent: re-running against an existing email/phone finds that user, resets its password to
whatever you passed, and grants the role if it doesn't already have it — it never creates a
duplicate account or a duplicate role grant.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import re
import sys

import pyotp

from app.core.config import get_settings
from app.db import (
    models_registry,  # noqa: F401  (registers every module's tables for FK resolution)
)
from app.db.session import AsyncSessionLocal
from app.domain.phone import normalize_ethiopian_phone
from app.modules.auth.security import encrypt_secret, hash_password
from app.modules.users.models import UserRole
from app.modules.users.repository import (
    create_user,
    get_role_by_name,
    get_user_by_email,
    get_user_by_phone,
    user_role_names,
)

_PHONE_SUBSCRIBER_RE = re.compile(r"^[79]\d{8}$")


def _prompt_for_credentials() -> tuple[str, str]:
    """Phone-first, not email — the login UI only has a phone number field right now, so an
    account created with only an email has no way to actually log in through it."""
    while True:
        phone_raw = input("Phone number (9 digits, starting with 9 or 7, e.g. 911234567): ").strip()
        if _PHONE_SUBSCRIBER_RE.fullmatch(phone_raw):
            break
        print("That doesn't look like a valid number — 9 digits, starting with 9 or 7.")

    while True:
        password = getpass.getpass("Password (6-15 characters): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords didn't match — try again.")
            continue
        if not (6 <= len(password) <= 15):
            print("Password must be 6-15 characters.")
            continue
        break

    return phone_raw, password


async def _run(*, email: str | None, phone: str | None, password: str, role_name: str) -> None:
    settings = get_settings()

    async with AsyncSessionLocal() as session:
        role = await get_role_by_name(session, role_name)
        if role is None:
            print(
                f"Role '{role_name}' doesn't exist yet — run `python -m app.db.seed` first.",
                file=sys.stderr,
            )
            sys.exit(1)

        user = None
        if email:
            user = await get_user_by_email(session, email)
        elif phone:
            user = await get_user_by_phone(session, phone)

        if user is not None:
            print(f"Found existing user {user.id} ({email or phone}) — updating it in place.")
            user.password_hash = hash_password(password)
            if role_name not in user_role_names(user):
                session.add(UserRole(user_id=user.id, role_id=role.id))
        else:
            user = await create_user(
                session,
                email=email,
                phone=phone,
                password_hash=hash_password(password),
                status="ACTIVE",
            )
            session.add(UserRole(user_id=user.id, role_id=role.id))
            print(f"Created user {user.id} ({email or phone})")

        secret = pyotp.random_base32()
        user.totp_secret_encrypted = encrypt_secret(secret, settings=settings)
        user.mfa_enabled = True

        await session.commit()

    account_name = email or phone or str(user.id)
    uri = pyotp.TOTP(secret).provisioning_uri(name=account_name, issuer_name=settings.mfa_issuer_name)

    print(f"\n{role_name} ready: {account_name}")
    print(f"TOTP secret (manual entry): {secret}")
    print(f"Provisioning URI (scan as a QR code): {uri}")
    print(
        "\nAdd this to an authenticator app now. Your first login will return an MFA "
        "challenge (mfa_token) — complete it via POST /auth/mfa/verify with the 6-digit code "
        "before any admin action will work."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email")
    parser.add_argument("--phone", help="9 digits, starting with 9 or 7 — e.g. 911234567.")
    parser.add_argument("--password")
    parser.add_argument(
        "--role",
        default="SUPER_ADMIN",
        choices=["SUPPORT", "AUCTION_MANAGER", "FINANCE_MANAGER", "ADMIN", "SUPER_ADMIN"],
    )
    args = parser.parse_args()

    phone: str | None
    if not args.email and not args.phone and not args.password:
        phone_raw, password = _prompt_for_credentials()
        email = None
        phone = normalize_ethiopian_phone(phone_raw)
    else:
        if not args.email and not args.phone:
            parser.error("Provide --email or --phone (or run with no arguments for an interactive prompt)")
        if not args.password:
            parser.error("Provide --password (or run with no arguments for an interactive prompt)")
        email = args.email
        phone = normalize_ethiopian_phone(args.phone) if args.phone else None
        password = args.password

    asyncio.run(_run(email=email, phone=phone, password=password, role_name=args.role))


if __name__ == "__main__":
    main()
