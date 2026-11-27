"""Shared helper for writing audit log entries from any module.

Call this inside the same transaction as the state change it records, so a rollback of the
mutation also rolls back the audit row (atomicity requirement from docs/database.md).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.models import AuditLog


async def write_audit_log(
    session: AsyncSession,
    *,
    action: str,
    actor_user_id: uuid.UUID | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    ip_address: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    session.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            ip_address=ip_address,
            event_metadata=metadata or {},
        )
    )
