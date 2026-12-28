"""
Common Pydantic schemas used across multiple routes and services.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationInfo(BaseModel):
    """Metadata regarding paginated results."""
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Number of items per page")
    total: int = Field(..., description="Total matching items in database")
    total_pages: int = Field(..., description="Total pages available")
    has_next: bool = Field(..., description="True if next page is available")
    has_previous: bool = Field(..., description="True if previous page is available")


class SuccessResponse(BaseModel, Generic[T]):
    """Standard success response format."""
    success: bool = Field(True, description="Indicates operation success status")
    message: str = Field(..., description="A human-readable response message")
    data: T = Field(None, description="The payload of the response")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard success response format for paginated queries."""
    success: bool = Field(True, description="Indicates operation success status")
    message: str = Field(..., description="A human-readable response message")
    data: list[T] = Field(..., description="List of items for the current page")
    pagination: PaginationInfo = Field(..., description="Pagination metadata")
