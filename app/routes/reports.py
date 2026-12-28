"""
Report generation and export history routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from app.dependencies import get_catalyst_service, get_current_user, get_app_settings
from app.repositories.report_repository import ReportRepository
from app.repositories.case_repository import CaseRepository
from app.repositories.victim_repository import VictimRepository
from app.repositories.accused_repository import AccusedRepository
from app.repositories.complainant_repository import ComplainantRepository
from app.schemas.common import SuccessResponse
from app.schemas.report import ReportRequest, ReportResponse
from app.services.case_service import CaseService
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


def get_report_service(
    catalyst_service=Depends(get_catalyst_service),
    settings=Depends(get_app_settings)
) -> ReportService:
    report_repo = ReportRepository(catalyst_service)
    
    case_repo = CaseRepository(catalyst_service)
    victim_repo = VictimRepository(catalyst_service)
    accused_repo = AccusedRepository(catalyst_service)
    complainant_repo = ComplainantRepository(catalyst_service)
    case_service = CaseService(case_repo, victim_repo, accused_repo, complainant_repo)
    
    return ReportService(report_repo, case_service, catalyst_service, settings)


@router.post("/generate", response_model=SuccessResponse[ReportResponse])
async def generate_report(
    payload: ReportRequest,
    current_user: dict = Depends(get_current_user),
    service: ReportService = Depends(get_report_service)
):
    """Compile case summary text file, upload to Catalyst File Store and return metadata details."""
    officer_email = current_user.get("email", "officer@ksp.gov.in")
    report = service.generate_report(
        report_type=payload.report_type,
        officer_email=officer_email,
        case_id=payload.case_id,
        file_format=payload.format
    )
    return SuccessResponse(
        message="Report generated successfully",
        data=report
    )


@router.get("", response_model=SuccessResponse[list[dict]])
async def list_reports(
    current_user: dict = Depends(get_current_user),
    service: ReportService = Depends(get_report_service)
):
    """Retrieve history logs list of previously compiled system reports."""
    reports = service.list_generated_reports()
    return SuccessResponse(
        message="Reports log listing retrieved successfully",
        data=reports
    )
