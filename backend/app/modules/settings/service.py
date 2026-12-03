from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.admin.audit import write_audit_log
from app.modules.settings import repository as settings_repo
from app.modules.settings.schemas import (
    AdminSettingsRead,
    AppSettingsRead,
    AppSettingsUpdateRequest,
    MaintenanceStatusRead,
    SecurityConfigRead,
)


async def get_admin_settings(session: AsyncSession, *, env_settings: Settings) -> AdminSettingsRead:
    row = await settings_repo.get_settings_row(session)
    await session.commit()
    return AdminSettingsRead(
        app_settings=AppSettingsRead.model_validate(row),
        security_config=SecurityConfigRead(
            admin_access_restriction_enabled=env_settings.admin_access_restriction_enabled,
            admin_allowed_networks=[str(n) for n in env_settings.admin_allowed_networks],
        ),
    )


async def update_app_settings(
    session: AsyncSession, data: AppSettingsUpdateRequest, *, actor_id: uuid.UUID
) -> AppSettingsRead:
    row = await settings_repo.get_settings_row(session)

    # `exclude_unset`, not a per-field `is not None` check: `maintenance_message` is itself
    # nullable, so a request that explicitly clears it (`"maintenance_message": null`) must be
    # distinguishable from one that simply didn't mention the field at all — `is not None`
    # would silently ignore the clear and leave the old message stuck forever.
    changes: dict[str, object] = {}
    for field, value in data.model_dump(exclude_unset=True).items():
        if getattr(row, field) != value:
            changes[field] = value
            setattr(row, field, value)

    if changes:
        await write_audit_log(
            session, action="settings.update", actor_user_id=actor_id, target_type="app_settings",
            target_id=str(row.id), metadata=changes,
        )
    await session.commit()
    if changes:
        # `updated_at` has `onupdate=func.now()` — only known once the DB actually computes
        # it, same reasoning as the refresh in `get_settings_row`.
        await session.refresh(row)
    return AppSettingsRead.model_validate(row)


async def get_maintenance_status(session: AsyncSession) -> MaintenanceStatusRead:
    row = await settings_repo.get_settings_row(session)
    await session.commit()
    return MaintenanceStatusRead(
        maintenance_mode=row.maintenance_mode, maintenance_message=row.maintenance_message
    )


async def get_max_bids_per_batch(session: AsyncSession) -> int:
    row = await settings_repo.get_settings_row(session)
    return row.max_bids_per_batch
