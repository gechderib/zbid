"""Admin user management — list, suspend/reactivate, and role grant/revoke. Permission-gated
at the router (USER_VIEW for reads, USER_SUSPEND for status changes, ROLE_MANAGE for role
changes — docs/security.md §3); this module only assumes the caller already has it.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import ALL_ROLES
from app.modules.admin.audit import write_audit_log
from app.modules.users import repository as users_repo
from app.modules.users.models import User
from app.modules.users.schemas import AdminUserListResponse, AdminUserRead

# Every account keeps this one — it's granted automatically at registration (repository.py
# `create_user`) and isn't something an admin action should ever be able to strip, since
# nothing in the permission model depends on removing it and doing so has no defined meaning.
_PROTECTED_ROLE = "CUSTOMER"


def _to_admin_user_read(user: User) -> AdminUserRead:
    return AdminUserRead(
        id=user.id,
        email=user.email,
        phone=user.phone,
        status=user.status,
        mfa_enabled=user.mfa_enabled,
        has_password=user.password_hash is not None,
        roles=users_repo.user_role_names(user),
        created_at=user.created_at,
    )


async def list_admin_users(
    session: AsyncSession, *, search: str | None, status: str | None, limit: int, offset: int
) -> AdminUserListResponse:
    users, total = await users_repo.list_users(
        session, search=search, status=status, limit=limit, offset=offset
    )
    return AdminUserListResponse(items=[_to_admin_user_read(u) for u in users], total=total)


async def get_admin_user(session: AsyncSession, user_id: uuid.UUID) -> AdminUserRead:
    user = await users_repo.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return _to_admin_user_read(user)


async def suspend_user(
    session: AsyncSession, user_id: uuid.UUID, *, actor_id: uuid.UUID
) -> AdminUserRead:
    if user_id == actor_id:
        raise ConflictError("You can't suspend your own account")
    user = await users_repo.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundError("User not found")
    if user.status != "SUSPENDED":
        user.status = "SUSPENDED"
        await write_audit_log(
            session, action="user.suspend", actor_user_id=actor_id, target_type="user",
            target_id=str(user.id),
        )
        await session.commit()
    return _to_admin_user_read(user)


async def reactivate_user(
    session: AsyncSession, user_id: uuid.UUID, *, actor_id: uuid.UUID
) -> AdminUserRead:
    user = await users_repo.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundError("User not found")
    if user.status == "SUSPENDED":
        user.status = "ACTIVE"
        await write_audit_log(
            session, action="user.reactivate", actor_user_id=actor_id, target_type="user",
            target_id=str(user.id),
        )
        await session.commit()
    return _to_admin_user_read(user)


async def assign_role(
    session: AsyncSession, user_id: uuid.UUID, role_name: str, *, actor_id: uuid.UUID
) -> AdminUserRead:
    if role_name not in ALL_ROLES:
        raise ConflictError(f"Unknown role: {role_name}")
    user = await users_repo.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundError("User not found")

    role = await users_repo.get_role_by_name(session, role_name)
    if role is None:
        raise ConflictError(f"Role '{role_name}' hasn't been seeded yet (run `python -m app.db.seed`)")

    if await users_repo.add_user_role(session, user, role):
        await write_audit_log(
            session, action="user.role_grant", actor_user_id=actor_id, target_type="user",
            target_id=str(user.id), metadata={"role": role_name},
        )
        await session.commit()
        # `expire_on_commit=False` (app/db/session.py) means `user.roles` — already loaded
        # above, before this grant — is never invalidated by the commit on its own; without
        # this, the re-fetch below would silently return the pre-grant role list.
        session.expire(user, ["roles"])
    return await get_admin_user(session, user_id)


async def remove_role(
    session: AsyncSession, user_id: uuid.UUID, role_name: str, *, actor_id: uuid.UUID
) -> AdminUserRead:
    if role_name == _PROTECTED_ROLE:
        raise ConflictError("Every account keeps the CUSTOMER role")
    if user_id == actor_id and role_name in ("ADMIN", "SUPER_ADMIN"):
        raise ConflictError("You can't remove your own admin access")

    user = await users_repo.get_user_by_id(session, user_id)
    if user is None:
        raise NotFoundError("User not found")

    if await users_repo.remove_user_role(session, user, role_name):
        await write_audit_log(
            session, action="user.role_revoke", actor_user_id=actor_id, target_type="user",
            target_id=str(user.id), metadata={"role": role_name},
        )
        await session.commit()
        session.expire(user, ["roles"])
    return await get_admin_user(session, user_id)
