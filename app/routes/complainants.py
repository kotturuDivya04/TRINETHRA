"""
Complainant sub-entity routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.complainant_repository import ComplainantRepository
from app.schemas.common import SuccessResponse
from app.schemas.complainant import ComplainantCreate, ComplainantUpdate, ComplainantResponse

router = APIRouter(prefix="/complainants", tags=["Complainants"])


def get_complainant_repo(catalyst_service=Depends(get_catalyst_service)) -> ComplainantRepository:
    return ComplainantRepository(catalyst_service)


@router.get("", response_model=SuccessResponse[list[ComplainantResponse]])
async def list_complainants(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Retrieve paginated list of complainants."""
    complainants = repo.list_all(limit=limit, offset=offset)
    return SuccessResponse(
        message="Complainants retrieved successfully",
        data=complainants
    )


@router.post("", response_model=SuccessResponse[ComplainantResponse])
async def create_complainant(
    payload: ComplainantCreate,
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Register a new complainant associated with a case."""
    comp = repo.create(payload.model_dump())
    return SuccessResponse(
        message="Complainant registered successfully",
        data=comp
    )


@router.get("/case/{case_id}", response_model=SuccessResponse[list[ComplainantResponse]])
async def list_complainants_by_case(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Retrieve all complainants linked to a specific case FIR."""
    complainants = repo.list_by_case(case_id)
    return SuccessResponse(
        message="Complainants retrieved successfully",
        data=complainants
    )


@router.get("/{complainant_id}", response_model=SuccessResponse[ComplainantResponse])
async def get_complainant_details(
    complainant_id: int,
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Fetch details of a single complainant by identifier."""
    comp = repo.get_by_id(complainant_id)
    return SuccessResponse(
        message="Complainant details retrieved successfully",
        data=comp
    )


@router.put("/{complainant_id}", response_model=SuccessResponse[ComplainantResponse])
async def update_complainant(
    complainant_id: int,
    payload: ComplainantUpdate,
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Modify details of an existing complainant record."""
    comp = repo.update(complainant_id, payload.model_dump(exclude_unset=True))
    return SuccessResponse(
        message="Complainant updated successfully",
        data=comp
    )


@router.delete("/{complainant_id}", response_model=SuccessResponse[dict])
async def delete_complainant(
    complainant_id: int,
    current_user: dict = Depends(get_current_user),
    repo: ComplainantRepository = Depends(get_complainant_repo)
):
    """Delete a complainant record from the database."""
    repo.delete(complainant_id)
    return SuccessResponse(
        message="Complainant deleted successfully",
        data={"complainant_id": complainant_id}
    )
