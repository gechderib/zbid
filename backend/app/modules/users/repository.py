from __future__ import annotations

import uuid

from sqlalchemy import select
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
