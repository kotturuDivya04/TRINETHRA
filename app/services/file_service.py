"""
File upload and management service mapping to Catalyst File Store and Evidence Vault.
Supports all 3 Evidence Vault modes: Image, Document, and Text Note.
All items are linked directly to CaseMasterID.
"""

from __future__ import annotations

import mimetypes
import os
import time
from typing import Optional, Tuple

from app.config import Settings
from app.exceptions.handler import NotFoundException, BadRequestException
from app.logging.config import get_logger
from app.repositories.evidence_repository import EvidenceRepository
from app.services.catalyst_service import CatalystService

logger = get_logger(__name__)

# File extension mappings for modes
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
DOCUMENT_EXTENSIONS = {".pdf", ".txt", ".doc", ".docx", ".csv", ".xlsx", ".json", ".xml", ".odt", ".rtf"}


class FileService:
    """
    Manages evidence files across Image, Document, and Text Note modes.
    Links each evidence item to its CaseMasterID.
    """

    def __init__(self, catalyst_service: CatalystService, settings: Settings) -> None:
        self.catalyst_service = catalyst_service
        self.settings = settings
        self.evidence_repo = EvidenceRepository(catalyst_service)

    def _determine_mode(self, filename: str, content_type: Optional[str] = None) -> str:
        """Classify file into 'image' or 'document' mode based on extension/MIME."""
        ext = os.path.splitext(filename)[1].lower()
        if ext in IMAGE_EXTENSIONS:
            return "image"
        if content_type and content_type.startswith("image/"):
            return "image"
        return "document"

    def upload_evidence(
        self,
        file_name: str,
        file_content: bytes,
        case_id: int = 1,
        content_type: Optional[str] = None,
        mode: Optional[str] = None
    ) -> dict:
        """
        Upload an Image or Document evidence item linked to CaseMasterID.
        """
        if not file_name or not file_name.strip():
            raise BadRequestException("file_name is required")

        # Determine mode if not explicitly provided
        detected_mode = mode or self._determine_mode(file_name, content_type)
        mime = content_type or mimetypes.guess_type(file_name)[0] or "application/octet-stream"

        # Unique file ID
        file_id = str(int(time.time() * 1000))

        # 1. Store file bytes
        self.evidence_repo.save_file_bytes(file_id, file_content)

        # 2. Try Catalyst File Store upload if configured
        catalyst_file_id = None
        try:
            folder_id_str = self.settings.catalyst_folder_id
            if folder_id_str and folder_id_str.strip().isdigit():
                folder_id = int(folder_id_str.strip())
                res = self.catalyst_service.upload_file(folder_id, file_name, file_content)
                catalyst_file_id = res.get("ROWID") or res.get("id")
        except Exception as exc:
            logger.debug("Catalyst File Store upload skipped or failed (local storage active): %s", exc)

        # 3. Create Evidence Metadata record linked to CaseMasterID
        record_data = {
            "file_id": file_id,
            "catalyst_file_id": catalyst_file_id,
            "case_id": case_id,
            "file_name": file_name,
            "file_type": mime,
            "mode": detected_mode,
            "size": len(file_content),
            "note_text": "",
        }
        saved_record = self.evidence_repo.create_evidence(record_data)

        return {
            "file_id": file_id,
            "file_name": file_name,
            "case_id": saved_record.get("case_id"),
            "CaseMasterID": saved_record.get("CaseMasterID"),
            "mode": detected_mode,
            "size": len(file_content),
            "content_type": mime,
            "url": f"/api/v1/files/download?file_id={file_id}",
            "preview_url": f"/api/v1/files/preview?file_id={file_id}",
        }

    def save_text_note(self, case_id: int, note_text: str, title: Optional[str] = None) -> dict:
        """
        Save an evidence text note linked to CaseMasterID without requiring a physical file.
        Mode: 'note' / 'text_note'
        """
        if not note_text or not note_text.strip():
            raise BadRequestException("note_text cannot be empty")

        file_id = str(int(time.time() * 1000))
        file_name = title.strip() if title and title.strip() else f"Note_{file_id[:8]}.txt"
        note_bytes = note_text.encode("utf-8")

        # Save note content as text file bytes for preview/download capability
        self.evidence_repo.save_file_bytes(file_id, note_bytes)

        record_data = {
            "file_id": file_id,
            "case_id": case_id,
            "file_name": file_name,
            "file_type": "text/plain",
            "mode": "note",
            "size": len(note_bytes),
            "note_text": note_text.strip(),
        }
        saved_record = self.evidence_repo.create_evidence(record_data)

        return {
            "file_id": file_id,
            "file_name": file_name,
            "case_id": saved_record.get("case_id"),
            "CaseMasterID": saved_record.get("CaseMasterID"),
            "mode": "note",
            "note_text": note_text.strip(),
            "size": len(note_bytes),
            "content_type": "text/plain",
            "url": f"/api/v1/files/download?file_id={file_id}",
            "preview_url": f"/api/v1/files/preview?file_id={file_id}",
        }

    def get_evidence_catalog(self, case_id: int) -> list[dict]:
        """
        Retrieve all evidence items (Image, Document, Text Note) for a specific FIR/CaseMasterID.
        """
        items = self.evidence_repo.list_by_case(case_id)
        return items

    def download_evidence(self, file_id: str | int) -> Tuple[bytes, str, str]:
        """
        Download evidence content. Returns (file_bytes, filename, content_type).
        """
        meta = self.evidence_repo.get_by_file_id(file_id)
        fid = str(file_id)

        # 1. Try local storage
        file_bytes = self.evidence_repo.read_file_bytes(fid)

        # 2. If not in local storage and catalyst_file_id exists, try Catalyst File Store
        if file_bytes is None and meta and meta.get("catalyst_file_id"):
            try:
                folder_id_str = self.settings.catalyst_folder_id
                if folder_id_str and folder_id_str.strip().isdigit():
                    folder_id = int(folder_id_str.strip())
                    file_bytes = self.catalyst_service.download_file(folder_id, meta["catalyst_file_id"])
            except Exception as exc:
                logger.debug("Catalyst File Store download failed: %s", exc)

        if file_bytes is None:
            # If it's a note, generate content from note_text
            if meta and meta.get("note_text"):
                file_bytes = meta["note_text"].encode("utf-8")
            else:
                raise NotFoundException(f"Evidence file with ID '{file_id}' not found.")

        filename = meta.get("file_name") if meta else f"evidence_{file_id}"
        content_type = meta.get("file_type") if meta else "application/octet-stream"
        return file_bytes, filename, content_type

    def delete_evidence(self, file_id: str | int) -> bool:
        """Delete evidence file and record."""
        meta = self.evidence_repo.get_by_file_id(file_id)
        if meta and meta.get("catalyst_file_id"):
            try:
                folder_id_str = self.settings.catalyst_folder_id
                if folder_id_str and folder_id_str.strip().isdigit():
                    self.catalyst_service.delete_file(int(folder_id_str.strip()), meta["catalyst_file_id"])
            except Exception:
                pass

        return self.evidence_repo.delete_by_file_id(file_id)
