from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.core.permissions import ROLE_MANAGE, USER_SUSPEND, USER_VIEW
from app.db.session import get_db_session
from app.modules.auth.dependencies import CurrentPrincipal, get_current_user, require_permission
from app.modules.auth.security import hash_password
from app.modules.users import repository as users_repo
from app.modules.users import service
from app.modules.users.models import User
from app.modules.users.schemas import (
    AdminUserListResponse,
    AdminUserRead,
    AssignRoleRequest,
    UserRead,
)

router = APIRouter(prefix="/me", tags=["users"])
admin_router = APIRouter(prefix="/admin/users", tags=["admin-users"])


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
        display_name=user.profile.display_name if user.profile else None,
    )


@router.get("", response_model=UserRead)
async def get_me(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> UserRead:
    await session.refresh(user, ["profile"])
    return _to_user_read(user)


@router.patch("", response_model=UserRead)
async def update_me(
    data: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> UserRead:
    await session.refresh(user, ["profile"])
    if user.profile is not None:
        if data.display_name is not None:
            user.profile.display_name = data.display_name
        if data.locale is not None:
            user.profile.locale = data.locale
        if data.timezone is not None:
            user.profile.timezone = data.timezone
    await session.commit()
    await session.refresh(user, ["profile"])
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


# ---- Admin (require_permission enforces RBAC + MFA — docs/security.md §3) ----


@admin_router.get("", response_model=AdminUserListResponse)
async def list_admin_users(
    principal: CurrentPrincipal = Depends(require_permission(USER_VIEW)),
    session: AsyncSession = Depends(get_db_session),
    search: str | None = None,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> AdminUserListResponse:
    capped_limit = min(limit, 100)
    return await service.list_admin_users(
        session, search=search, status=status, limit=capped_limit, offset=offset
    )


@admin_router.get("/{user_id}", response_model=AdminUserRead)
async def get_admin_user(
    user_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(USER_VIEW)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminUserRead:
    return await service.get_admin_user(session, user_id)


@admin_router.post("/{user_id}/suspend", response_model=AdminUserRead)
async def suspend_user(
    user_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(USER_SUSPEND)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminUserRead:
    return await service.suspend_user(session, user_id, actor_id=principal.user_id)


@admin_router.post("/{user_id}/reactivate", response_model=AdminUserRead)
async def reactivate_user(
    user_id: uuid.UUID,
    principal: CurrentPrincipal = Depends(require_permission(USER_SUSPEND)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminUserRead:
    return await service.reactivate_user(session, user_id, actor_id=principal.user_id)


@admin_router.post("/{user_id}/roles", response_model=AdminUserRead)
async def assign_role(
    user_id: uuid.UUID,
    data: AssignRoleRequest,
    principal: CurrentPrincipal = Depends(require_permission(ROLE_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminUserRead:
    return await service.assign_role(session, user_id, data.role, actor_id=principal.user_id)


@admin_router.delete("/{user_id}/roles/{role_name}", response_model=AdminUserRead)
async def remove_role(
    user_id: uuid.UUID,
    role_name: str,
    principal: CurrentPrincipal = Depends(require_permission(ROLE_MANAGE)),
    session: AsyncSession = Depends(get_db_session),
) -> AdminUserRead:
    return await service.remove_role(session, user_id, role_name, actor_id=principal.user_id)
