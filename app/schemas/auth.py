"""
Authentication request and response validation schemas.
"""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Payload representing login request."""
    email: EmailStr = Field(..., description="Officer email address registered with Catalyst")
    password: str = Field(..., description="Plain-text password")


class UserDetail(BaseModel):
    """Public user attributes."""
    user_id: str = Field(..., description="Unique Zoho Catalyst User ID")
    email: str = Field(..., description="Registered user email")
    name: str = Field(..., description="Full name of the officer")
    role: str = Field(..., description="User access role (e.g. admin, officer)")


class LoginResponseData(BaseModel):
    """Payload containing session details."""
    token: str = Field(..., description="JSON Web Token (JWT)")
    token_type: str = Field("Bearer", description="Type of authorization scheme")
    user: UserDetail = Field(..., description="Public attributes of the authenticated user")
