from __future__ import annotations

import re

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.modules.users.schemas import UserRead

# Ethiopian mobile numbers only: country code 251 + a 9-digit subscriber number starting
# with 9 (standard mobile) or 7 (the newer range) — e.g. "251911234567". The frontend shows
# "+251" as a fixed prefix and only collects the 9 digits; this is the full stored/submitted
# value either way.
_PHONE_RE = re.compile(r"^251[79]\d{8}$")


def _validate_phone(phone: str | None) -> str | None:
    if phone is not None and not _PHONE_RE.fullmatch(phone):
        raise ValueError("Phone must be 251 followed by a 9-digit number starting with 9 or 7")
    return phone


class RegisterRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None)
    password: str = Field(min_length=6, max_length=6)
    display_name: str | None = Field(default=None, max_length=100)

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v: str | None) -> str | None:
        return _validate_phone(v)

    @model_validator(mode="after")
    def _require_identifier(self) -> RegisterRequest:
        if not self.email and not self.phone:
            raise ValueError("Either email or phone is required")
        return self


class LoginRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    password: str

    @field_validator("phone")
    @classmethod
    def _check_phone(cls, v: str | None) -> str | None:
        return _validate_phone(v)

    @model_validator(mode="after")
    def _require_identifier(self) -> LoginRequest:
        if not self.email and not self.phone:
            raise ValueError("Either email or phone is required")
        return self


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class MfaRequiredResponse(BaseModel):
    mfa_required: bool = True
    mfa_token: str


class MfaVerifyRequest(BaseModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=6)


class MfaEnrollResponse(BaseModel):
    secret: str
    provisioning_uri: str


class MfaEnableRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class TelegramAuthRequest(BaseModel):
    init_data: str


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
