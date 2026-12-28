"""
Victim validation schemas matching Catalyst Victim table.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class VictimCreate(BaseModel):
    """Schema for adding a new victim."""
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    VictimName: str = Field(..., description="Full name of the victim")
    AgeYear: Optional[int] = Field(None, ge=0, le=125, description="Age of the victim")
    Gender: Optional[str] = Field(None, description="Gender of the victim (e.g. Male, Female, Other)")


class VictimUpdate(BaseModel):
    """Schema for updating victim details."""
    VictimName: Optional[str] = Field(None)
    AgeYear: Optional[int] = Field(None, ge=0, le=125)
    Gender: Optional[str] = Field(None)


class VictimResponse(BaseModel):
    """API representation of a victim."""
    VictimMasterID: Optional[int] = Field(None, description="Victim numeric identifier")
    CaseMasterID: int = Field(..., description="Foreign key linking to the CaseMaster table")
    VictimName: str = Field(..., description="Full name of the victim")
    AgeYear: Optional[int] = Field(None, description="Age of the victim")
    Gender: Optional[str] = Field(None, description="Gender of the victim (e.g. Male, Female, Other)")
    ROWID: int = Field(..., description="Zoho Catalyst unique identifier")
    created_at: str = Field(..., description="Record creation timestamp")
    updated_at: Optional[str] = Field(None, description="Record last modification timestamp")

    model_config = {
        "populate_by_name": True,
        "from_attributes": True
    }
