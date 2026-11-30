"""Integration tests against a real Postgres + Redis (see tests/conftest.py for the
connection defaults; CI provisions matching service containers in .github/workflows/ci.yml).
Requires migrations + `python -m app.db.seed` to have been run first.
"""

from __future__ import annotations

import uuid

import jwt
import pyotp
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.modules.auth.security import JWT_ALGORITHM
from app.modules.users.models import Role, UserRole


def _unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


def _unique_phone() -> str:
    # 251 + 9 (mobile range) + 8 more digits — the only format the API now accepts.
    return f"2519{uuid.uuid4().int % 10**8:08d}"


async def _assign_role(user_id: uuid.UUID, role_name: str) -> None:
    async with AsyncSessionLocal() as session:
        role = (
            await session.execute(select(Role).where(Role.name == role_name))
        ).scalar_one()
        session.add(UserRole(user_id=user_id, role_id=role.id))
        await session.commit()


def _decode(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(token, settings.secret_key, algorithms=[JWT_ALGORITHM])


async def test_register_login_me_refresh_logout(client):
    email = _unique_email()
    password = "pin123"

    register_resp = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_name": "Test User"},
    )
    assert register_resp.status_code == 201, register_resp.text
    body = register_resp.json()
    assert body["email"] == email
    assert body["roles"] == ["CUSTOMER"]

    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login_resp.status_code == 200, login_resp.text
    tokens = login_resp.json()
    access_token = tokens["access_token"]
    assert "zbid_refresh_token" in login_resp.cookies

    claims = _decode(access_token)
    assert claims["mfa_verified"] is True  # CUSTOMER role never requires MFA

    me_resp = await client.get(
        "/api/v1/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == email

    refresh_resp = await client.post(
        "/api/v1/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"}
    )
    assert refresh_resp.status_code == 200, refresh_resp.text
    new_access_token = refresh_resp.json()["access_token"]
    assert new_access_token != access_token

    logout_resp = await client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 204

    # The rotated-away-from token must now be rejected as reuse of a revoked token, and must
    # revoke the whole session family rather than silently no-op.
    reuse_resp = await client.post(
        "/api/v1/auth/refresh", headers={"X-Requested-With": "XMLHttpRequest"}
    )
    assert reuse_resp.status_code in (401, 403)


async def test_register_and_login_with_phone_only(client):
    """onebid.et-style minimal signup: phone + password, no email at all — exercises the
    phone lookup path specifically, which (unlike email) didn't used to eager-load roles and
    crashed the first time `user.roles` was touched after login."""
    phone = _unique_phone()
    password = "pin123"

    register_resp = await client.post(
        "/api/v1/auth/register", json={"phone": phone, "password": password}
    )
    assert register_resp.status_code == 201, register_resp.text
    assert register_resp.json()["phone"] == phone
    assert register_resp.json()["email"] is None

    login_resp = await client.post(
        "/api/v1/auth/login", json={"phone": phone, "password": password}
    )
    assert login_resp.status_code == 200, login_resp.text
    assert login_resp.json()["user"]["roles"] == ["CUSTOMER"]

    me_resp = await client.get(
        "/api/v1/me", headers={"Authorization": f"Bearer {login_resp.json()['access_token']}"}
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["phone"] == phone


async def test_login_rejects_wrong_password(client):
    email = _unique_email()
    password = "pin123"
    await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )

    resp = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "wrong-password-entirely"}
    )
    assert resp.status_code == 401


async def test_duplicate_registration_rejected(client):
    email = _unique_email()
    payload = {"email": email, "password": "pin123"}
    first = await client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


async def test_mfa_bootstrap_enroll_enable_and_subsequent_login_challenge(client):
    email = _unique_email()
    password = "pin123"

    register_resp = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    user_id = uuid.UUID(register_resp.json()["id"])
    await _assign_role(user_id, "FINANCE_MANAGER")

    # First login: role requires MFA, but it isn't enrolled yet — login still succeeds so
    # the user can reach the enrollment endpoint, but the token is NOT mfa_verified.
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login_resp.status_code == 200
    bootstrap_token = login_resp.json()["access_token"]
    assert _decode(bootstrap_token)["mfa_verified"] is False

    enroll_resp = await client.post(
        "/api/v1/auth/mfa/enroll",
        headers={"Authorization": f"Bearer {bootstrap_token}"},
    )
    assert enroll_resp.status_code == 200, enroll_resp.text
    secret = enroll_resp.json()["secret"]

    code = pyotp.TOTP(secret).now()
    enable_resp = await client.post(
        "/api/v1/auth/mfa/enable",
        json={"code": code},
        headers={"Authorization": f"Bearer {bootstrap_token}"},
    )
    assert enable_resp.status_code == 200, enable_resp.text
    assert _decode(enable_resp.json()["access_token"])["mfa_verified"] is True

    # Now that MFA is enabled, a fresh login must challenge for it instead of returning
    # tokens directly.
    second_login = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert second_login.status_code == 200
    challenge = second_login.json()
    assert challenge["mfa_required"] is True
    mfa_token = challenge["mfa_token"]

    bad_verify = await client.post(
        "/api/v1/auth/mfa/verify", json={"mfa_token": mfa_token, "code": "000000"}
    )
    assert bad_verify.status_code == 401

    good_code = pyotp.TOTP(secret).now()
    good_verify = await client.post(
        "/api/v1/auth/mfa/verify", json={"mfa_token": mfa_token, "code": good_code}
    )
    assert good_verify.status_code == 200, good_verify.text
    assert _decode(good_verify.json()["access_token"])["mfa_verified"] is True
