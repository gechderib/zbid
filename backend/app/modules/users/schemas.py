from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str | None
    phone: str | None
    status: str
    mfa_enabled: bool
    has_password: bool
    roles: list[str]
    display_name: str | None = None


# ---- Admin ----


class AdminUserRead(BaseModel):
    id: uuid.UUID
    email: str | None
    phone: str | None
    status: str
    mfa_enabled: bool
    has_password: bool
    roles: list[str]
    created_at: datetime


class AdminUserListResponse(BaseModel):
    items: list[AdminUserRead]
    total: int


class AssignRoleRequest(BaseModel):
    role: str
