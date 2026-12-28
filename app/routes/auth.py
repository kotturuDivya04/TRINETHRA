"""
Authentication route handlers.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from app.dependencies import get_app_settings, get_catalyst_service
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.auth import LoginRequest, LoginResponseData
from app.schemas.common import SuccessResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service(
    catalyst_service=Depends(get_catalyst_service),
    settings=Depends(get_app_settings)
) -> AuthService:
    repo = EmployeeRepository(catalyst_service)
    return AuthService(repo, settings)


@router.post("/login", response_model=SuccessResponse[LoginResponseData])
async def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Authenticate officer and issue JWT token."""
    res_data = auth_service.authenticate_officer(payload.email, payload.password)
    return SuccessResponse(
        message="Login successful",
        data=res_data
    )
