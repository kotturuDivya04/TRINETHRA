"""
Dashboard analytical validation schemas.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CaseStatusCount(BaseModel):
    """Aggregate case count per status."""
    status: str = Field(..., description="Case status label")
    count: int = Field(..., description="Number of cases")


class CaseTypeCount(BaseModel):
    """Aggregate case count per crime category."""
    crime_type: str = Field(..., description="Category or subhead of crime")
    count: int = Field(..., description="Number of cases")


class MonthlyCaseCount(BaseModel):
    """Aggregate case count per month."""
    month: str = Field(..., description="Month label (e.g. YYYY-MM)")
    count: int = Field(..., description="Number of cases registered")


class DashboardStats(BaseModel):
    """Analytical summary statistics displayed on the dashboard."""
    total_cases: int = Field(..., description="Total cases registered in system")
    under_investigation_cases: int = Field(..., description="Total cases with active investigation status")
    chargesheeted_cases: int = Field(..., description="Total cases that have been chargesheeted")
    closed_cases: int = Field(..., description="Total cases that are resolved / closed")
    status_distribution: list[CaseStatusCount] = Field(..., description="Grouped count by case status")
    crime_type_distribution: list[CaseTypeCount] = Field(..., description="Grouped count by crime category")
    monthly_trends: list[MonthlyCaseCount] = Field(..., description="Case registrations over time")
