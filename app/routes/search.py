"""
Unified search route handler.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.schemas.common import SuccessResponse
from app.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["Unified Search"])


def get_search_service(catalyst_service=Depends(get_catalyst_service)) -> SearchService:
    return SearchService(catalyst_service)


@router.get("", response_model=SuccessResponse[dict])
async def search(
    q: str = Query(..., min_length=2, description="The query string to search for"),
    current_user: dict = Depends(get_current_user),
    service: SearchService = Depends(get_search_service)
):
    """Execute unified search across cases (FIR), accused details, and victim statements."""
    results = service.unified_search(q)
    return SuccessResponse(
        message=f"Search completed for '{q}'",
        data=results
    )
