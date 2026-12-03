from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.permissions import SETTINGS_UPDATE, SETTINGS_VIEW
from app.db.session import get_db_session
from app.modules.auth.dependencies import CurrentPrincipal, require_permission
from app.modules.settings import service
from app.modules.settings.schemas import (
    AdminSettingsRead,
    AppSettingsRead,
    AppSettingsUpdateRequest,
    MaintenanceStatusRead,
)

router = APIRouter(tags=["settings"])
admin_router = APIRouter(prefix="/admin/settings", tags=["admin-settings"])


@router.get("/settings/maintenance", response_model=MaintenanceStatusRead)
async def get_maintenance_status(
    session: AsyncSession = Depends(get_db_session),
) -> MaintenanceStatusRead:
    """Public and unauthenticated — the frontend polls this to show (or hide) its site-wide
    maintenance banner, before the customer has even logged in."""
    return await service.get_maintenance_status(session)


@admin_router.get("", response_model=AdminSettingsRead)
async def get_admin_settings(
    principal: CurrentPrincipal = Depends(require_permission(SETTINGS_VIEW)),
    session: AsyncSession = Depends(get_db_session),
    env_settings: Settings = Depends(get_settings),
) -> AdminSettingsRead:
    return await service.get_admin_settings(session, env_settings=env_settings)


@admin_router.patch("", response_model=AppSettingsRead)
async def update_app_settings(
    data: AppSettingsUpdateRequest,
    principal: CurrentPrincipal = Depends(require_permission(SETTINGS_UPDATE)),
    session: AsyncSession = Depends(get_db_session),
) -> AppSettingsRead:
    return await service.update_app_settings(session, data, actor_id=principal.user_id)
