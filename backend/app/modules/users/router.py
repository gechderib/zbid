from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.security import hash_password
from app.modules.users import repository as users_repo
from app.modules.users.models import User
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/me", tags=["users"])


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)
    locale: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=50)


class SetPasswordRequest(BaseModel):
    password: str = Field(min_length=6, max_length=15)


def _to_user_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        has_password=user.password_hash is not None,
        roles=users_repo.user_role_names(user),
    )


@router.get("", response_model=UserRead)
async def get_me(user: User = Depends(get_current_user)) -> UserRead:
    return _to_user_read(user)


@router.patch("", response_model=UserRead)
async def update_me(
    data: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> UserRead:
    if user.profile is not None:
        if data.display_name is not None:
            user.profile.display_name = data.display_name
        if data.locale is not None:
            user.profile.locale = data.locale
        if data.timezone is not None:
            user.profile.timezone = data.timezone
    await session.commit()
    return _to_user_read(user)


@router.post("/password", status_code=204, response_model=None)
async def set_password(
    data: SetPasswordRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Lets an account created without one (e.g. via the Telegram bot's phone-share flow) add
    a password, so it can also log in through the website form — not a change of an existing
    password, which this deliberately doesn't support yet (no old-password confirmation here)."""
    if user.password_hash is not None:
        raise ConflictError(
            "Your account already has a password — changing an existing one isn't supported yet"
        )
    user.password_hash = hash_password(data.password)
    await session.commit()
