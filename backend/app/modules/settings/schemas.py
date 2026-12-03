from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AppSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    max_bids_per_batch: int
    maintenance_mode: bool
    maintenance_message: str | None
    updated_at: datetime


class AppSettingsUpdateRequest(BaseModel):
    max_bids_per_batch: int | None = Field(default=None, ge=1, le=200)
    maintenance_mode: bool | None = None
    maintenance_message: str | None = Field(default=None, max_length=500)


class SecurityConfigRead(BaseModel):
    """Read-only — these come from environment variables (app/core/config.py), not this
    module's DB-backed settings, so changing them means editing the deployment's env and
    restarting, never a PATCH here. Surfaced so an admin can actually see the current state
    instead of having to ask someone to check the server."""

    admin_access_restriction_enabled: bool
    admin_allowed_networks: list[str]


class AdminSettingsRead(BaseModel):
    app_settings: AppSettingsRead
    security_config: SecurityConfigRead


class MaintenanceStatusRead(BaseModel):
    """The one thing about settings a logged-out customer is ever allowed to see."""

    maintenance_mode: bool
    maintenance_message: str | None
