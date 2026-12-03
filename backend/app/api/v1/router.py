"""Aggregates all v1 routers. Each module's router is mounted here, never directly on the app."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1 import health
from app.middleware.admin_api_key import require_admin_api_key
from app.modules.admin.router import admin_router as audit_logs_admin_router
from app.modules.auctions.router import admin_router as auctions_admin_router
from app.modules.auctions.router import router as auctions_router
from app.modules.auth.router import router as auth_router
from app.modules.bidding.router import my_bids_router
from app.modules.notifications.router import router as notifications_router
from app.modules.payments.router import admin_router as payments_admin_router
from app.modules.payments.router import router as payments_router
from app.modules.payments.webhook_router import router as chapa_webhook_router
from app.modules.reports.router import admin_router as reports_admin_router
from app.modules.settings.router import admin_router as settings_admin_router
from app.modules.settings.router import router as settings_router
from app.modules.telegram.router import auth_router as telegram_auth_router
from app.modules.telegram.router import me_router as telegram_me_router
from app.modules.telegram.webhook_router import router as telegram_webhook_router
from app.modules.users.router import admin_router as users_admin_router
from app.modules.users.router import router as users_me_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth_router)
api_router.include_router(telegram_auth_router)
api_router.include_router(users_me_router)
api_router.include_router(telegram_me_router)
api_router.include_router(auctions_router)
api_router.include_router(my_bids_router)
api_router.include_router(notifications_router)
api_router.include_router(payments_router)
api_router.include_router(settings_router)
api_router.include_router(chapa_webhook_router)
api_router.include_router(telegram_webhook_router)
_ADMIN_API_KEY_DEP = [Depends(require_admin_api_key)]
api_router.include_router(auctions_admin_router, dependencies=_ADMIN_API_KEY_DEP)
api_router.include_router(users_admin_router, dependencies=_ADMIN_API_KEY_DEP)
api_router.include_router(payments_admin_router, dependencies=_ADMIN_API_KEY_DEP)
api_router.include_router(audit_logs_admin_router, dependencies=_ADMIN_API_KEY_DEP)
api_router.include_router(reports_admin_router, dependencies=_ADMIN_API_KEY_DEP)
api_router.include_router(settings_admin_router, dependencies=_ADMIN_API_KEY_DEP)
