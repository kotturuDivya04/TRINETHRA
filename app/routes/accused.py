"""
Accused sub-entity routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.accused_repository import AccusedRepository
from app.schemas.common import SuccessResponse
from app.schemas.accused import AccusedCreate, AccusedUpdate, AccusedResponse

router = APIRouter(prefix="/accused", tags=["Accused"])


def get_accused_repo(catalyst_service=Depends(get_catalyst_service)) -> AccusedRepository:
    return AccusedRepository(catalyst_service)


@router.get("", response_model=SuccessResponse[list[AccusedResponse]])
async def list_accused(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Retrieve paginated list of accused suspects."""
    accused_list = repo.list_all(limit=limit, offset=offset)
    return SuccessResponse(
        message="Accused list retrieved successfully",
        data=accused_list
    )


@router.post("", response_model=SuccessResponse[AccusedResponse])
async def create_accused(
    payload: AccusedCreate,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Register a new accused suspect associated with a case."""
    acc = repo.create(payload.model_dump())
    return SuccessResponse(
        message="Accused registered successfully",
        data=acc
    )


@router.get("/case/{case_id}", response_model=SuccessResponse[list[AccusedResponse]])
async def list_accused_by_case(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Retrieve all accused suspects linked to a specific case FIR."""
    accused = repo.list_by_case(case_id)
    return SuccessResponse(
        message="Accused retrieved successfully",
        data=accused
    )


@router.get("/alias/{alias}", response_model=SuccessResponse[list[dict]])
async def search_accused_by_alias(
    alias: str,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Search for suspects matching a specific alias or nickname."""
    matches = repo.search_by_alias(alias)
    return SuccessResponse(
        message="Alias search completed",
        data=matches
    )


@router.get("/{accused_id}", response_model=SuccessResponse[AccusedResponse])
async def get_accused_details(
    accused_id: int,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Fetch details of a single accused suspect by identifier."""
    acc = repo.get_by_id(accused_id)
    return SuccessResponse(
        message="Accused details retrieved successfully",
        data=acc
    )


@router.put("/{accused_id}", response_model=SuccessResponse[AccusedResponse])
async def update_accused(
    accused_id: int,
    payload: AccusedUpdate,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Modify details of an existing accused suspect record."""
    acc = repo.update(accused_id, payload.model_dump(exclude_unset=True))
    return SuccessResponse(
        message="Accused updated successfully",
        data=acc
    )


@router.delete("/{accused_id}", response_model=SuccessResponse[dict])
async def delete_accused(
    accused_id: int,
    current_user: dict = Depends(get_current_user),
    repo: AccusedRepository = Depends(get_accused_repo)
):
    """Delete an accused suspect record from the database."""
    repo.delete(accused_id)
    return SuccessResponse(
        message="Accused deleted successfully",
        data={"accused_id": accused_id}
    )
