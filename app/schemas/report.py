"""
Report generation validation schemas.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    """Payload representing a report generation request."""
    report_type: str = Field(..., description="Type of report (e.g., CASE_SUMMARY, MONTHLY_STATION_SUMMARY)")
    case_id: Optional[int] = Field(None, description="Optional target Case ID for case-specific reports")
    start_date: Optional[date] = Field(None, description="Start date for range-bound statistics")
    end_date: Optional[date] = Field(None, description="End date for range-bound statistics")
    format: str = Field("PDF", description="Output report format (e.g., PDF, XLSX, CSV)")


class ReportResponse(BaseModel):
    """Metadata representing a generated report document."""
    report_id: str = Field(..., description="Unique report identifier or Zoho file ID")
    file_name: str = Field(..., description="Generated report file name")
    file_url: str = Field(..., description="Download URL or retrieval endpoint path")
    generated_at: datetime = Field(..., description="Timestamp of report generation")
