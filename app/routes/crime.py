"""
Crime categories directory routes.
Queries Catalyst CaseCategory table with fallback to standard categories.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from app.dependencies import get_catalyst_service, get_current_user
from app.schemas.common import SuccessResponse
from app.services.catalyst_service import CatalystService

router = APIRouter(prefix="/crime", tags=["Crime Categories"])


@router.get("/categories", response_model=SuccessResponse[list[str]])
async def list_crime_categories(
    current_user: dict = Depends(get_current_user),
    catalyst_service: CatalystService = Depends(get_catalyst_service),
):
    """Retrieve list of crime categories / subheads supported by the department."""
    try:
        q = "SELECT CaseCategory.LookupValue FROM CaseCategory"
        res = catalyst_service.execute_query(q)
        if res:
            categories = [
                row["CaseCategory"]["LookupValue"]
                for row in res
                if "CaseCategory" in row and row["CaseCategory"].get("LookupValue")
            ]
            if categories:
                return SuccessResponse(
                    message="Crime categories retrieved successfully",
                    data=categories
                )
    except Exception:
        pass

    fallback_categories = [
        "Theft",
        "Cybercrime",
        "Murder",
        "Assault",
        "Fraud",
        "Robbery",
        "Narcotics",
        "Kidnapping",
        "Economic Offences",
        "Sexual Offences"
    ]
    return SuccessResponse(
        message="Crime categories retrieved successfully",
        data=fallback_categories
    )
