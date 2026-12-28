"""
Case (FIR) route handlers.
"""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.case_repository import CaseRepository
from app.repositories.victim_repository import VictimRepository
from app.repositories.accused_repository import AccusedRepository
from app.repositories.complainant_repository import ComplainantRepository
from app.schemas.case import CaseCreate, CaseUpdate, CaseResponse
from app.schemas.common import SuccessResponse, PaginatedResponse, PaginationInfo
from app.services.case_service import CaseService

router = APIRouter(prefix="/cases", tags=["Cases (FIR)"])


def get_case_service(catalyst_service=Depends(get_catalyst_service)) -> CaseService:
    case_repo = CaseRepository(catalyst_service)
    victim_repo = VictimRepository(catalyst_service)
    accused_repo = AccusedRepository(catalyst_service)
    complainant_repo = ComplainantRepository(catalyst_service)
    return CaseService(case_repo, victim_repo, accused_repo, complainant_repo)


@router.post("", response_model=SuccessResponse[dict])
async def register_case(
    payload: CaseCreate,
    current_user: dict = Depends(get_current_user),
    service: CaseService = Depends(get_case_service)
):
    """Register a new case / FIR entry in the platform."""
    res = service.register_case(payload.model_dump())
    return SuccessResponse(
        message="Case registered successfully",
        data=res
    )


@router.get("", response_model=PaginatedResponse[CaseResponse])
async def list_cases(
    UnitID: Optional[int] = Query(None, description="Filter by Unit ID"),
    district: Optional[str] = Query(None, description="Filter by district or unit"),
    CaseStatusID: Optional[int] = Query(None, description="Filter by case status ID"),
    status: Optional[str] = Query(None, description="Filter by case status"),
    CaseCategoryID: Optional[int] = Query(None, description="Filter by crime category ID"),
    crime_type: Optional[str] = Query(None, description="Filter by crime category"),
    start_date: Optional[str] = Query(None, description="Filter by start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="Filter by end date YYYY-MM-DD"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
    service: CaseService = Depends(get_case_service)
):
    """Retrieve a list of cases filtered by unit/district, category, status, and dates."""
    eff_unit = UnitID
    if eff_unit is None and district and district.isdigit():
        eff_unit = int(district)

    eff_status = CaseStatusID
    if eff_status is None and status and status.isdigit():
        eff_status = int(status)

    eff_cat = CaseCategoryID
    if eff_cat is None and crime_type and crime_type.isdigit():
        eff_cat = int(crime_type)

    filters = {
        "UnitID": eff_unit,
        "CaseStatusID": eff_status,
        "CaseCategoryID": eff_cat,
        "start_date": start_date,
        "end_date": end_date
    }
    cases, total = service.list_cases(filters, page, limit)
    
    total_pages = (total + limit - 1) // limit
    pagination = PaginationInfo(
        page=page,
        limit=limit,
        total=total,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_previous=page > 1
    )

    return PaginatedResponse(
        message="Cases retrieved successfully",
        data=cases,
        pagination=pagination
    )


@router.get("/{case_id}", response_model=SuccessResponse[dict])
async def get_case_details(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    service: CaseService = Depends(get_case_service)
):
    """Fetch complete details of a case including associated complainants, victims, and suspects."""
    data = service.get_case_by_id(case_id)
    return SuccessResponse(
        message="Case details retrieved successfully",
        data=data
    )


@router.put("/{case_id}", response_model=SuccessResponse[CaseResponse])
async def update_case(
    case_id: int,
    payload: CaseUpdate,
    current_user: dict = Depends(get_current_user),
    service: CaseService = Depends(get_case_service)
):
    """Update general fields of a case (e.g. status details or description)."""
    case = service.update_case(case_id, payload.model_dump(exclude_unset=True))
    return SuccessResponse(
        message="Case updated successfully",
        data=case
    )


@router.delete("/{case_id}", response_model=SuccessResponse[dict])
async def delete_case(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    service: CaseService = Depends(get_case_service)
):
    """Remove a case record from the platform."""
    service.delete_case(case_id)
    return SuccessResponse(
        message="Case deleted successfully",
        data={"case_id": case_id}
    )
