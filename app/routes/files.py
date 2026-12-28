"""
File and Evidence Vault routing.
Supports 3 modes:
1. Image (JPG, PNG, WebP)
2. Document (PDF, TXT, DOCX, etc.)
3. Text Note (raw textual observations without physical files)

All evidence items are linked to CaseMasterID and retrievable via evidence catalog.
"""

from __future__ import annotations

import os
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, Response, Query, Body
from pydantic import BaseModel

from app.dependencies import get_catalyst_service, get_current_user, get_app_settings
from app.schemas.common import SuccessResponse
from app.services.file_service import FileService

router = APIRouter(prefix="/files", tags=["Evidence Files & Evidence Vault"])


class NotePayload(BaseModel):
    case_id: int
    note_text: str
    title: Optional[str] = None


def get_file_service(
    catalyst_service=Depends(get_catalyst_service),
    settings=Depends(get_app_settings)
) -> FileService:
    return FileService(catalyst_service, settings)


@router.post("/upload", response_model=SuccessResponse[dict])
async def upload_evidence_file(
    file: UploadFile = File(...),
    case_id: Optional[int] = Form(1),
    mode: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    service: FileService = Depends(get_file_service)
):
    """
    Upload an evidence file (Image or Document) to Evidence Vault.
    Linked to CaseMasterID.
    """
    content = await file.read()
    res = service.upload_evidence(
        file_name=file.filename,
        file_content=content,
        case_id=case_id or 1,
        content_type=file.content_type,
        mode=mode
    )
    return SuccessResponse(
        message="Evidence uploaded successfully",
        data=res
    )


@router.post("/note", response_model=SuccessResponse[dict])
async def create_text_note_evidence(
    payload: NotePayload,
    current_user: dict = Depends(get_current_user),
    service: FileService = Depends(get_file_service)
):
    """
    Save an Evidence Text Note linked to CaseMasterID without requiring a physical file.
    """
    res = service.save_text_note(
        case_id=payload.case_id,
        note_text=payload.note_text,
        title=payload.title
    )
    return SuccessResponse(
        message="Evidence text note recorded successfully",
        data=res
    )


@router.get("/case/{case_id}", response_model=SuccessResponse[list])
async def get_case_evidence_catalog(
    case_id: int,
    current_user: dict = Depends(get_current_user),
    service: FileService = Depends(get_file_service)
):
    """
    Retrieve the Evidence Catalog for a specific FIR/CaseMasterID.
    Returns all Image, Document, and Text Note exhibits.
    """
    items = service.get_evidence_catalog(case_id)
    return SuccessResponse(
        message=f"Evidence catalog for Case #{case_id} retrieved successfully",
        data=items
    )


@router.get("/catalog", response_model=SuccessResponse[list])
async def get_evidence_catalog_query(
    case_id: int = Query(..., description="Target CaseMasterID / Case ID"),
    current_user: dict = Depends(get_current_user),
    service: FileService = Depends(get_file_service)
):
    """Alias to query evidence catalog via query parameter ?case_id=..."""
    items = service.get_evidence_catalog(case_id)
    return SuccessResponse(
        message=f"Evidence catalog for Case #{case_id} retrieved successfully",
        data=items
    )


@router.get("/preview")
async def preview_evidence_file(
    file_id: str = Query(..., description="Evidence file identifier"),
    service: FileService = Depends(get_file_service)
):
    """
    Inline preview of evidence files (Images, PDFs, Text Notes) directly in the browser.
    """
    file_bytes, filename, content_type = service.download_evidence(file_id)
    return Response(
        content=file_bytes,
        media_type=content_type,
        headers={"Content-Disposition": f"inline; filename={filename}"}
    )


@router.get("/download")
async def download_evidence_file(
    file_id: str = Query(..., description="Catalyst unique file identifier"),
    service: FileService = Depends(get_file_service)
):
    """
    Download evidence file from Evidence Vault as an attachment.
    """
    file_bytes, filename, content_type = service.download_evidence(file_id)
    return Response(
        content=file_bytes,
        media_type=content_type or "application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.delete("/delete", response_model=SuccessResponse[dict])
async def delete_evidence_file(
    file_id: str = Query(..., description="Evidence file identifier to remove"),
    current_user: dict = Depends(get_current_user),
    service: FileService = Depends(get_file_service)
):
    """Delete evidence file exhibit from Evidence Vault."""
    service.delete_evidence(file_id)
    return SuccessResponse(
        message="Evidence file deleted successfully",
        data={"file_id": file_id}
    )
