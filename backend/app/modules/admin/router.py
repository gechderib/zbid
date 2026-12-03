from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AUDIT_VIEW
from app.db.session import get_db_session
from app.modules.admin import repository as admin_repo
from app.modules.admin.schemas import AuditLogListResponse, AuditLogRead
from app.modules.auth.dependencies import CurrentPrincipal, require_permission

admin_router = APIRouter(prefix="/admin/audit-logs", tags=["admin-audit"])


@admin_router.get("", response_model=AuditLogListResponse)
async def list_audit_logs(
    principal: CurrentPrincipal = Depends(require_permission(AUDIT_VIEW)),
    session: AsyncSession = Depends(get_db_session),
    action: str | None = None,
    target_type: str | None = None,
    actor_user_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> AuditLogListResponse:
    capped_limit = min(limit, 100)
    logs, total = await admin_repo.list_audit_logs(
        session,
        action=action,
        target_type=target_type,
        actor_user_id=actor_user_id,
        limit=capped_limit,
        offset=offset,
    )
    return AuditLogListResponse(items=[AuditLogRead.model_validate(log) for log in logs], total=total)
