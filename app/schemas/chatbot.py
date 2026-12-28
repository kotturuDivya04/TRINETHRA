"""
Chatbot request and response schemas matching Zoho QuickML RAG requirements.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field, model_validator


class ChatbotRequest(BaseModel):
    """Payload representing a chat request to the AI assistant."""
    query: Optional[str] = Field(None, description="The user query or prompt")
    message: Optional[str] = Field(None, description="The user query or prompt (alias)")
    context: Optional[dict] = Field(None, description="Optional metadata context")

    @model_validator(mode="after")
    def validate_query(self) -> "ChatbotRequest":
        q = (self.query or self.message or "").strip()
        if not q:
            raise ValueError("Either 'query' or 'message' must be provided.")
        return self

    @property
    def effective_query(self) -> str:
        return (self.query or self.message or "").strip()


class ChatbotResponse(BaseModel):
    """Payload representing a chat response from the AI assistant."""
    answer: str = Field(..., description="The generated response text from the chatbot service")
    response: str = Field(..., description="The generated response text (alias)")
    sources: list[str] = Field(default_factory=list, description="Source documents or references from RAG")

    @classmethod
    def create(cls, text: str, sources: list[str] | None = None) -> "ChatbotResponse":
        return cls(answer=text, response=text, sources=sources or [])


class ChatbotAsyncSubmitResponse(BaseModel):
    """Payload returned immediately when submitting an asynchronous chat query."""
    job_id: str = Field(..., description="Unique UUID identifying the async query job")
    status: str = Field("PROCESSING", description="Current status: PROCESSING, COMPLETED, or FAILED")
    poll_url: str = Field(..., description="URL to poll for job progress and results")
    created_at: float = Field(..., description="Timestamp when the job was submitted")


class ChatbotJobStatusResponse(BaseModel):
    """Payload returned when polling for an async job status or result."""
    job_id: str = Field(..., description="Unique UUID of the query job")
    query: str = Field(..., description="The original query submitted")
    status: str = Field(..., description="PROCESSING, COMPLETED, or FAILED")
    answer: Optional[str] = Field(None, description="Generated response if completed")
    response: Optional[str] = Field(None, description="Alias for answer")
    sources: list[str] = Field(default_factory=list, description="Extracted source references")
    error: Optional[str] = Field(None, description="Error message if failed")
    created_at: float = Field(..., description="Job creation timestamp")
    completed_at: Optional[float] = Field(None, description="Job completion timestamp")
    elapsed_seconds: Optional[float] = Field(None, description="Total execution duration in seconds")

