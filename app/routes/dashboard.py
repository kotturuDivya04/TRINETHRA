"""
Dashboard analytical route handlers.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.common import SuccessResponse
from app.schemas.dashboard import DashboardStats
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def get_dashboard_service(catalyst_service=Depends(get_catalyst_service)) -> DashboardService:
    repo = DashboardRepository(catalyst_service)
    return DashboardService(repo)


@router.get("/stats", response_model=SuccessResponse[DashboardStats])
async def get_stats(
    current_user: dict = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service)
):
    """Retrieve operational dashboard statistics and month-over-month case trends."""
    data = service.get_dashboard_summary()
    return SuccessResponse(
        message="Dashboard stats retrieved successfully",
        data=data
    )
