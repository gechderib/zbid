from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.modules.users.schemas import UserRead


class RegisterRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    password: str = Field(min_length=10, max_length=128)
    display_name: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def _require_identifier(self) -> RegisterRequest:
        if not self.email and not self.phone:
            raise ValueError("Either email or phone is required")
        return self


class LoginRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    password: str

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
