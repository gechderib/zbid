from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import REPORTS_VIEW
from app.db.session import get_db_session
from app.modules.auth.dependencies import CurrentPrincipal, require_permission
from app.modules.reports import service
from app.modules.reports.schemas import ReportsSummary

admin_router = APIRouter(prefix="/admin/reports", tags=["admin-reports"])


@admin_router.get("/summary", response_model=ReportsSummary)
async def get_reports_summary(
    principal: CurrentPrincipal = Depends(require_permission(REPORTS_VIEW)),
    session: AsyncSession = Depends(get_db_session),
) -> ReportsSummary:
    return await service.get_reports_summary(session)
