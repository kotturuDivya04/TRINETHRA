"""
Complainant validation schemas matching Catalyst ComplainantDetails table.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class ComplainantCreate(BaseModel):
    """Schema for adding a new complainant."""
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    ComplainantName: str = Field(..., description="Full name of the complainant")
    AgeYear: Optional[int] = Field(None, ge=0, le=125, description="Age of the complainant")
    Occupation: Optional[str] = Field(None, description="Occupation")
    Religion: Optional[str] = Field(None, description="Religion")
    Caste: Optional[str] = Field(None, description="Caste")
    Gender: Optional[str] = Field(None, description="Gender (e.g. Male, Female, Other)")


class ComplainantUpdate(BaseModel):
    """Schema for updating complainant details."""
    ComplainantName: Optional[str] = Field(None)
    AgeYear: Optional[int] = Field(None, ge=0, le=125)
    Occupation: Optional[str] = Field(None)
    Religion: Optional[str] = Field(None)
    Caste: Optional[str] = Field(None)
    Gender: Optional[str] = Field(None)


class ComplainantResponse(BaseModel):
    """API representation of a complainant."""
    ComplainantID: Optional[int] = Field(None, description="Complainant numeric identifier")
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    ComplainantName: str = Field(..., description="Full name of the complainant")
    AgeYear: Optional[int] = Field(None, description="Age of the complainant")
    Occupation: Optional[str] = Field(None, description="Occupation")
    Religion: Optional[str] = Field(None, description="Religion")
    Caste: Optional[str] = Field(None, description="Caste")
    Gender: Optional[str] = Field(None, description="Gender")
    ROWID: int = Field(..., description="Zoho Catalyst unique identifier")
    created_at: str = Field(..., description="Record creation timestamp")
    updated_at: Optional[str] = Field(None, description="Record last modification timestamp")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True
    }
