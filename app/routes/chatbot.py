"""
AI Chatbot assistant routing queries via Zoho QuickML RAG.
Provides POST /api/chat/ask, POST /api/v1/chatbot, asynchronous polling APIs, and status checks.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from app.dependencies import get_app_settings, get_catalyst_service
from app.schemas.chatbot import (
    ChatbotRequest,
    ChatbotResponse,
    ChatbotAsyncSubmitResponse,
    ChatbotJobStatusResponse
)
from app.schemas.common import SuccessResponse
from app.services.chatbot_service import ChatbotService

router = APIRouter(prefix="/chat", tags=["Chatbot Assistant (Zoho QuickML RAG)"])


def get_chatbot_service(
    settings=Depends(get_app_settings),
    catalyst_service=Depends(get_catalyst_service)
) -> ChatbotService:
    return ChatbotService(settings, catalyst_service)


@router.post("/ask", response_model=SuccessResponse[ChatbotResponse])
async def ask_rag(
    payload: ChatbotRequest,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Forward queries synchronously to Zoho QuickML RAG assistant service.
    Accepts: {"query": "user question"} (or {"message": "..."})
    Returns answer extracted from QuickML RAG with source document references.
    Excluded from JWT authentication for demonstration/audit.
    """
    query_text = payload.effective_query
    answer, sources = await service.get_rag_response(query_text, payload.context)

    return SuccessResponse(
        message="Response generated successfully",
        data=ChatbotResponse.create(text=answer, sources=sources)
    )


@router.post("/ask-async", response_model=SuccessResponse[ChatbotAsyncSubmitResponse])
async def ask_rag_async(
    payload: ChatbotRequest,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Submit a query for background execution by Zoho QuickML RAG.
    Returns immediately with a job_id without holding open the HTTP connection.
    Excluded from JWT authentication.
    """
    query_text = payload.effective_query
    job_data = await service.submit_async_job(query_text, payload.context)
    job_id = job_data["job_id"]

    return SuccessResponse(
        message="Query submitted for asynchronous processing",
        data=ChatbotAsyncSubmitResponse(
            job_id=job_id,
            status=job_data["status"],
            poll_url=f"/api/v1/chatbot/job/{job_id}",
            created_at=job_data["created_at"]
        )
    )


@router.get("/job/{job_id}", response_model=SuccessResponse[ChatbotJobStatusResponse])
async def get_rag_job_status(
    job_id: str,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Poll the status of an asynchronous query job.
    Returns PROCESSING, COMPLETED, or FAILED along with generated answers and genuine sources.
    Excluded from JWT authentication.
    """
    job_data = await service.get_job_status(job_id)
    if not job_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chatbot job {job_id} not found."
        )

    msg = "Job completed successfully" if job_data.get("status") == "COMPLETED" else "Job is processing"
    if job_data.get("status") == "FAILED":
        msg = "Job processing failed"

    return SuccessResponse(
        message=msg,
        data=ChatbotJobStatusResponse(
            job_id=job_data["job_id"],
            query=job_data["query"],
            status=job_data["status"],
            answer=job_data.get("answer"),
            response=job_data.get("response") or job_data.get("answer"),
            sources=job_data.get("sources") or [],
            error=job_data.get("error"),
            created_at=job_data["created_at"],
            completed_at=job_data.get("completed_at"),
            elapsed_seconds=job_data.get("elapsed_seconds")
        )
    )


# Backward-compatible alias for /api/v1/chatbot
legacy_router = APIRouter(prefix="/chatbot", tags=["Chatbot Assistant (Zoho QuickML RAG)"])


@legacy_router.post("", response_model=SuccessResponse[ChatbotResponse])
async def legacy_chat_query(
    payload: ChatbotRequest,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """Legacy synchronous alias routing to Zoho QuickML RAG. Excluded from JWT authentication."""
    query_text = payload.effective_query
    answer, sources = await service.get_rag_response(query_text, payload.context)

    return SuccessResponse(
        message="Response generated successfully",
        data=ChatbotResponse.create(text=answer, sources=sources)
    )


@legacy_router.post("/ask-async", response_model=SuccessResponse[ChatbotAsyncSubmitResponse])
async def legacy_ask_rag_async(
    payload: ChatbotRequest,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """Legacy alias: Submit query for background execution. Excluded from JWT authentication."""
    query_text = payload.effective_query
    job_data = await service.submit_async_job(query_text, payload.context)
    job_id = job_data["job_id"]

    return SuccessResponse(
        message="Query submitted for asynchronous processing",
        data=ChatbotAsyncSubmitResponse(
            job_id=job_id,
            status=job_data["status"],
            poll_url=f"/api/v1/chatbot/job/{job_id}",
            created_at=job_data["created_at"]
        )
    )


@legacy_router.get("/job/{job_id}", response_model=SuccessResponse[ChatbotJobStatusResponse])
async def legacy_get_rag_job_status(
    job_id: str,
    service: ChatbotService = Depends(get_chatbot_service)
):
    """Legacy alias: Poll async query job status. Excluded from JWT authentication."""
    job_data = await service.get_job_status(job_id)
    if not job_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chatbot job {job_id} not found."
        )

    msg = "Job completed successfully" if job_data.get("status") == "COMPLETED" else "Job is processing"
    if job_data.get("status") == "FAILED":
        msg = "Job processing failed"

    return SuccessResponse(
        message=msg,
        data=ChatbotJobStatusResponse(
            job_id=job_data["job_id"],
            query=job_data["query"],
            status=job_data["status"],
            answer=job_data.get("answer"),
            response=job_data.get("response") or job_data.get("answer"),
            sources=job_data.get("sources") or [],
            error=job_data.get("error"),
            created_at=job_data["created_at"],
            completed_at=job_data.get("completed_at"),
            elapsed_seconds=job_data.get("elapsed_seconds")
        )
    )


@legacy_router.get("/status", response_model=SuccessResponse[dict])
async def chatbot_config_status(
    service: ChatbotService = Depends(get_chatbot_service)
):
    """
    Non-sensitive diagnostic endpoint reporting configuration status of QuickML RAG.
    Returns boolean flags indicating which required parameters are detected.
    """
    status_flags = service.get_credential_status()
    all_configured = all(status_flags.values())
    return SuccessResponse(
        message="QuickML RAG configuration status checked",
        data={
            "all_configured": all_configured,
            "variables": status_flags
        }
    )

