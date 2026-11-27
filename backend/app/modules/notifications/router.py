from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.session import get_db_session
from app.modules.auth.dependencies import get_current_user
from app.modules.notifications import repository as notifications_repo
from app.modules.notifications.schemas import NotificationRead
from app.modules.users.models import User

router = APIRouter(prefix="/me/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
async def list_my_notifications(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
    limit: int = 20,
    offset: int = 0,
) -> list[NotificationRead]:
    capped_limit = min(limit, 100)
    notifications = await notifications_repo.list_for_user(
        session, user.id, limit=capped_limit, offset=offset
    )
    return [NotificationRead.model_validate(n) for n in notifications]


@router.post("/{notification_id}/read", response_model=NotificationRead)
async def mark_notification_read(
    notification_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> NotificationRead:
    notification = await notifications_repo.mark_read(session, user.id, notification_id)
    if notification is None:
        raise NotFoundError("Notification not found")
    await session.commit()
    return NotificationRead.model_validate(notification)
