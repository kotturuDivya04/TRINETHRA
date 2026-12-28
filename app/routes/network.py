"""
Network mapping routes for criminal association analysis.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.network_repository import NetworkRepository
from app.schemas.common import SuccessResponse
from app.schemas.network import NetworkGraph
from app.services.network_service import NetworkService

router = APIRouter(prefix="/network", tags=["Network Analysis"])


def get_network_service(catalyst_service=Depends(get_catalyst_service)) -> NetworkService:
    repo = NetworkRepository(catalyst_service)
    return NetworkService(repo)


@router.get("/accused/{accused_id}", response_model=SuccessResponse[NetworkGraph])
async def get_accused_network_graph(
    accused_id: int,
    current_user: dict = Depends(get_current_user),
    service: NetworkService = Depends(get_network_service)
):
    """Retrieve full criminal relationship nodes and links map associated with an accused suspect."""
    graph_data = service.generate_suspect_network(accused_id)
    return SuccessResponse(
        message="Suspect network compiled successfully",
        data=graph_data
    )
