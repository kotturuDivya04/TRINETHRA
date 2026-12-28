"""
Victim sub-entity routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.victim_repository import VictimRepository
from app.schemas.common import SuccessResponse
from app.schemas.victim import VictimCreate, VictimUpdate, VictimResponse

router = APIRouter(prefix="/victims", tags=["Victims"])


def get_victim_repo(catalyst_service=Depends(get_catalyst_service)) -> VictimRepository:
    return VictimRepository(catalyst_service)


@router.get("", response_model=SuccessResponse[list[VictimResponse]])
async def list_victims(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Retrieve paginated list of victims."""
    victims = repo.list_all(limit=limit, offset=offset)
    return SuccessResponse(
        message="Victims retrieved successfully",
        data=victims
    )


@router.post("", response_model=SuccessResponse[VictimResponse])
async def create_victim(
    payload: VictimCreate,
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Register a new victim associated with a case."""
    vic = repo.create(payload.model_dump())
    return SuccessResponse(
        message="Victim registered successfully",
        data=vic
    )


@router.get("/case/{case_id}", response_model=SuccessResponse[list[VictimResponse]])
async def list_victims_by_case(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Retrieve all victims linked to a specific case FIR."""
    victims = repo.list_by_case(case_id)
    return SuccessResponse(
        message="Victims retrieved successfully",
        data=victims
    )


@router.get("/{victim_id}", response_model=SuccessResponse[VictimResponse])
async def get_victim_details(
    victim_id: int,
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Fetch details of a single victim by identifier."""
    vic = repo.get_by_id(victim_id)
    return SuccessResponse(
        message="Victim details retrieved successfully",
        data=vic
    )


@router.put("/{victim_id}", response_model=SuccessResponse[VictimResponse])
async def update_victim(
    victim_id: int,
    payload: VictimUpdate,
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Modify details of an existing victim record."""
    vic = repo.update(victim_id, payload.model_dump(exclude_unset=True))
    return SuccessResponse(
        message="Victim updated successfully",
        data=vic
    )


@router.delete("/{victim_id}", response_model=SuccessResponse[dict])
async def delete_victim(
    victim_id: int,
    current_user: dict = Depends(get_current_user),
    repo: VictimRepository = Depends(get_victim_repo)
):
    """Delete a victim record from the database."""
    repo.delete(victim_id)
    return SuccessResponse(
        message="Victim deleted successfully",
        data={"victim_id": victim_id}
    )
