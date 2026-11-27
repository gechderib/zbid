"""Seeds the RBAC roles/permissions tables from app/core/permissions.py.

Idempotent — safe to run after every deploy. Run with: `python -m app.db.seed`.
"""

from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.core.logging import get_logger
from app.core.permissions import ALL_PERMISSIONS, ALL_ROLES, ROLE_PERMISSIONS
from app.db.session import AsyncSessionLocal
from app.modules.users.models import Permission, Role, RolePermission

logger = get_logger(__name__)


async def seed_rbac() -> None:
    async with AsyncSessionLocal() as session:
        existing_roles = {
            r.name: r for r in (await session.execute(select(Role))).scalars().all()
        }
        for role_name in ALL_ROLES:
            if role_name not in existing_roles:
                role = Role(name=role_name)
                session.add(role)
                await session.flush()
                existing_roles[role_name] = role

        existing_permissions = {
            p.name: p for p in (await session.execute(select(Permission))).scalars().all()
        }
        for permission_name in ALL_PERMISSIONS:
            if permission_name not in existing_permissions:
                permission = Permission(name=permission_name)
                session.add(permission)
                await session.flush()
                existing_permissions[permission_name] = permission

        existing_role_permissions = {
            (rp.role_id, rp.permission_id)
            for rp in (await session.execute(select(RolePermission))).scalars().all()
        }
        for role_name, permission_names in ROLE_PERMISSIONS.items():
            role = existing_roles[role_name]
            for permission_name in permission_names:
                permission = existing_permissions[permission_name]
                if (role.id, permission.id) not in existing_role_permissions:
                    session.add(RolePermission(role_id=role.id, permission_id=permission.id))

        await session.commit()
    logger.info("rbac.seeded", roles=len(ALL_ROLES), permissions=len(ALL_PERMISSIONS))


if __name__ == "__main__":
    asyncio.run(seed_rbac())
