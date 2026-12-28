"""
Case (FIR) validation schemas matching Catalyst CaseMaster table.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class CaseCreate(BaseModel):
    """Schema for registering a new case."""
    CrimeNo: str = Field(..., description="Unique FIR/Crime Number")
    CaseNo: str = Field(..., description="Case number")
    CrimeRegisteredDate: str = Field(..., description="Date/time when crime was registered (YYYY-MM-DD HH:MM:SS)")
    EmployeeID: Optional[int] = Field(None, description="Assigned IO Employee ID")
    UnitID: int = Field(..., description="Police Unit ID")
    CaseCategoryID: int = Field(..., description="Case Category ID")
    GravityOffenceID: int = Field(..., description="Gravity of Offence ID")
    CrimeMajorHeadID: int = Field(..., description="Major Crime Head ID")
    CrimeMinorHeadID: int = Field(..., description="Minor Crime Head ID")
    CaseStatusID: int = Field(..., description="Case Status ID")
    IncidentFromDate: Optional[str] = Field(None, description="Incident start datetime")
    IncidentToDate: Optional[str] = Field(None, description="Incident end datetime")
    InfoReceivedUnitDate: Optional[str] = Field(None, description="Info received datetime")
    Latitude: Optional[float] = Field(None, description="Latitude coordinate")
    Longitude: Optional[float] = Field(None, description="Longitude coordinate")
    BriefFacts: Optional[str] = Field(None, description="Brief facts / narrative of the case")


class CaseUpdate(BaseModel):
    """Schema for updating existing case details."""
    CrimeNo: Optional[str] = Field(None)
    CaseNo: Optional[str] = Field(None)
    CrimeRegisteredDate: Optional[str] = Field(None)
    EmployeeID: Optional[int] = Field(None)
    UnitID: Optional[int] = Field(None)
    CaseCategoryID: Optional[int] = Field(None)
    GravityOffenceID: Optional[int] = Field(None)
    CrimeMajorHeadID: Optional[int] = Field(None)
    CrimeMinorHeadID: Optional[int] = Field(None)
    CaseStatusID: Optional[int] = Field(None)
    IncidentFromDate: Optional[str] = Field(None)
    IncidentToDate: Optional[str] = Field(None)
    InfoReceivedUnitDate: Optional[str] = Field(None)
    Latitude: Optional[float] = Field(None)
    Longitude: Optional[float] = Field(None)
    BriefFacts: Optional[str] = Field(None)


class CaseResponse(BaseModel):
    """API representation of a Case."""
    CaseMasterID: Optional[int] = Field(None, description="Auto-assigned CaseMaster numeric identifier")
    CrimeNo: Optional[str] = Field(None, description="Unique FIR/Crime Number")
    CaseNo: Optional[str] = Field(None, description="Case number")
    CrimeRegisteredDate: Optional[str] = Field(None, description="Date when crime was registered")
    EmployeeID: Optional[int] = Field(None, description="Assigned IO Employee ID")
    UnitID: Optional[int] = Field(None, description="Unit ID")
    CaseCategoryID: Optional[int] = Field(None, description="Category ID")
    GravityOffenceID: Optional[int] = Field(None, description="Gravity of Offence ID")
    CrimeMajorHeadID: Optional[int] = Field(None, description="Major Crime Head ID")
    CrimeMinorHeadID: Optional[int] = Field(None, description="Minor Crime Head ID")
    CaseStatusID: Optional[int] = Field(None, description="Case Status ID")
    IncidentFromDate: Optional[str] = Field(None, description="Incident start datetime")
    IncidentToDate: Optional[str] = Field(None, description="Incident end datetime")
    InfoReceivedUnitDate: Optional[str] = Field(None, description="Info received datetime")
    Latitude: Optional[float] = Field(None, description="Latitude")
    Longitude: Optional[float] = Field(None, description="Longitude")
    BriefFacts: Optional[str] = Field(None, description="Brief facts of the case")
    ROWID: int = Field(..., description="Zoho Catalyst unique identifier")
    created_at: str = Field(..., description="Record creation timestamp")
    updated_at: Optional[str] = Field(None, description="Record last modification timestamp")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True
    }
