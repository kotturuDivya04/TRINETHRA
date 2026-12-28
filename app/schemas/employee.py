"""
Employee (Police Officer) validation schemas matching Catalyst Employee table.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class EmployeeBase(BaseModel):
    """Base fields representing an employee / police officer."""
    DistrictID: int = Field(..., description="District ID")
    UnitID: int = Field(..., description="Unit ID")
    RankID: Optional[int] = Field(None, description="Rank ID")
    DesignationID: Optional[int] = Field(None, description="Designation ID")
    KGID: str = Field(..., description="KGID")
    FirstName: str = Field(..., description="First Name of the officer")
    EmployeeDOB: Optional[str] = Field(None, description="Date of birth YYYY-MM-DD")
    GenderID: Optional[int] = Field(None, description="Gender ID")
    BloodGroupID: Optional[int] = Field(None, description="Blood Group ID")
    AppointmentDate: Optional[str] = Field(None, description="Appointment Date YYYY-MM-DD")


class EmployeeCreate(EmployeeBase):
    """Schema for creating a new employee."""
    pass


class EmployeeUpdate(BaseModel):
    """Schema for updating employee details."""
    DistrictID: Optional[int] = Field(None)
    UnitID: Optional[int] = Field(None)
    RankID: Optional[int] = Field(None)
    DesignationID: Optional[int] = Field(None)
    KGID: Optional[str] = Field(None)
    FirstName: Optional[str] = Field(None)
    EmployeeDOB: Optional[str] = Field(None)
    GenderID: Optional[int] = Field(None)
    BloodGroupID: Optional[int] = Field(None)
    AppointmentDate: Optional[str] = Field(None)


class EmployeeResponse(EmployeeBase):
    """API representation of an employee."""
    EmployeeID: Optional[int] = Field(None, description="Employee numeric identifier")
    ROWID: int = Field(..., description="Zoho Catalyst unique identifier")
    created_at: str = Field(..., description="Record creation timestamp")
    updated_at: Optional[str] = Field(None, description="Record last modification timestamp")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True
    }
