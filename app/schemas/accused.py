"""
Accused validation schemas matching Catalyst Accused table.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class AccusedCreate(BaseModel):
    """Schema for registering a new accused person."""
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    AccusedName: str = Field(..., description="Full name of the accused person")
    AgeYear: Optional[int] = Field(None, ge=0, le=125, description="Suspect age")
    Gender: Optional[str] = Field(None, description="Suspect gender")
    PersonID: Optional[str] = Field(None, description="Person ID")


class AccusedUpdate(BaseModel):
    """Schema for updating accused details."""
    AccusedName: Optional[str] = Field(None)
    AgeYear: Optional[int] = Field(None, ge=0, le=125)
    Gender: Optional[str] = Field(None)
    PersonID: Optional[str] = Field(None)


class AccusedResponse(BaseModel):
    """API representation of an accused person."""
    AccusedMasterID: Optional[int] = Field(None, description="Accused numeric identifier")
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    AccusedName: str = Field(..., description="Full name of the accused person")
    AgeYear: Optional[int] = Field(None, description="Suspect age")
    Gender: Optional[str] = Field(None, description="Suspect gender")
    PersonID: Optional[str] = Field(None, description="Person ID")
    ROWID: int = Field(..., description="Zoho Catalyst unique identifier")
    created_at: str = Field(..., description="Record creation timestamp")
    updated_at: Optional[str] = Field(None, description="Record last modification timestamp")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True
    }
