"""
Health check endpoints for backend and database connectivity.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from app.dependencies import get_catalyst_service
from app.services.catalyst_service import CatalystService

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def check_health():
    """Verify that the FastAPI backend application is running."""
    return {
        "success": True,
        "status": "UP",
        "message": "Backend service is healthy",
        "data": {"status": "UP"}
    }


@router.get("/database")
async def check_database_health(
    catalyst_service: CatalystService = Depends(get_catalyst_service)
):
    """
    Test connectivity to Zoho Catalyst by running a simple lookup.
    Returns backward-compatible response containing status at top level and inside data.status.
    """
    try:
        query = "SELECT CaseMaster.ROWID FROM CaseMaster LIMIT 1"
        catalyst_service.execute_query(query)
        return {
            "success": True,
            "status": "CONNECTED",
            "message": "Database connectivity check completed",
            "data": {"status": "CONNECTED"}
        }
    except Exception as exc:
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "status": "DISCONNECTED",
                "message": f"Database query failed: {exc}",
                "data": {"status": "DISCONNECTED", "error": str(exc)}
            }
        )
