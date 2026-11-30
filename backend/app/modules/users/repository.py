from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.users.models import Role, User, UserProfile, UserRole


async def get_user_by_id(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    stmt = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    stmt = (
        select(User)
        .where(User.email == email.lower())
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def get_user_by_phone(session: AsyncSession, phone: str) -> User | None:
    stmt = (
        select(User)
        .where(User.phone == phone)
        .options(selectinload(User.roles).selectinload(UserRole.role))
    )
    return (await session.execute(stmt)).scalar_one_or_none()


async def create_user(
    session: AsyncSession,
    *,
    email: str | None,
    phone: str | None,
    password_hash: str | None,
    status: str,
    display_name: str | None = None,
) -> User:
    user = User(
        email=email.lower() if email else None,
        phone=phone,
        password_hash=password_hash,
        status=status,
    )
    session.add(user)
    await session.flush()

    session.add(UserProfile(user_id=user.id, display_name=display_name))

    default_role = await get_role_by_name(session, "CUSTOMER")
    if default_role is not None:
        session.add(UserRole(user_id=user.id, role_id=default_role.id))

    return user


async def get_role_by_name(session: AsyncSession, name: str) -> Role | None:
    stmt = select(Role).where(Role.name == name)
    return (await session.execute(stmt)).scalar_one_or_none()


def user_role_names(user: User) -> list[str]:
    return [ur.role.name for ur in user.roles]


async def list_users(
    session: AsyncSession,
    *,
    search: str | None,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[User], int]:
    filters = []
    if search:
        filters.append(or_(User.email.ilike(f"%{search}%"), User.phone.ilike(f"%{search}%")))
    if status:
        filters.append(User.status == status)

    count_stmt = select(func.count()).select_from(User)
    for f in filters:
        count_stmt = count_stmt.where(f)
    total = (await session.execute(count_stmt)).scalar_one()

    stmt = (
        select(User)
        .options(selectinload(User.roles).selectinload(UserRole.role))
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    for f in filters:
        stmt = stmt.where(f)
    users = list((await session.execute(stmt)).scalars().all())
    return users, total


async def add_user_role(session: AsyncSession, user: User, role: Role) -> bool:
    """Returns False (no-op) if the user already has this role — granting the same role twice
    would otherwise violate `uq_user_roles_user_role`."""
    if any(ur.role_id == role.id for ur in user.roles):
        return False
    session.add(UserRole(user_id=user.id, role_id=role.id))
    return True


async def remove_user_role(session: AsyncSession, user: User, role_name: str) -> bool:
    existing = next((ur for ur in user.roles if ur.role.name == role_name), None)
    if existing is None:
        return False
    await session.delete(existing)
    return True
