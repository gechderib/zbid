from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.users import repository as users_repo
from app.modules.users.models import User
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/me", tags=["users"])


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)
    locale: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=50)


@router.get("", response_model=UserRead)
async def get_me(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead(
        id=user.id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        roles=users_repo.user_role_names(user),
    )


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
    return UserRead(
        id=user.id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        roles=users_repo.user_role_names(user),
    )
