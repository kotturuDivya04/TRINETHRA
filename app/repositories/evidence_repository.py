"""
Evidence repository managing forensic exhibits, documents, images, and text notes.
Stored in Catalyst Data Store / persistent database storage linked via CaseMasterID.
"""

from __future__ import annotations

import json
import os
import time
from typing import Optional

from app.logging.config import get_logger
from app.repositories.master_repository import BaseRepository

logger = get_logger(__name__)


class EvidenceRepository(BaseRepository):
    """
    Manages evidence items for cases across all 3 modes:
    - Image (JPG, PNG, WebP)
    - Document (PDF, TXT, DOCX, etc.)
    - Text Note (pure textual narrative/observation without a physical file)
    """

    TABLE_NAME = "Evidence"
    STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "storage", "evidence")

    def __init__(self, catalyst_service) -> None:
        super().__init__(catalyst_service)
        # Ensure persistent local storage directory exists for file bytes
        os.makedirs(self.STORAGE_DIR, exist_ok=True)

    def _get_case_master_id(self, case_id: int) -> int:
        """Resolve case_id to canonical CaseMasterID."""
        try:
            q = f"SELECT CaseMaster.CaseMasterID FROM CaseMaster WHERE CaseMaster.ROWID = {int(case_id)} OR CaseMaster.CaseMasterID = {int(case_id)} LIMIT 1"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("CaseMaster", rows[0])
                return int(data.get("CaseMasterID") or case_id)
        except Exception as exc:
            logger.debug("Failed to lookup CaseMasterID for %s: %s", case_id, exc)
        return int(case_id)

    def save_file_bytes(self, file_id: str, content: bytes) -> str:
        """Store raw file content on disk."""
        path = os.path.join(self.STORAGE_DIR, f"{file_id}.dat")
        with open(path, "wb") as f:
            f.write(content)
        return path

    def read_file_bytes(self, file_id: str) -> Optional[bytes]:
        """Read raw file content from disk."""
        path = os.path.join(self.STORAGE_DIR, f"{file_id}.dat")
        if os.path.exists(path):
            with open(path, "rb") as f:
                return f.read()
        return None

    def delete_file_bytes(self, file_id: str) -> bool:
        """Delete raw file content from disk."""
        path = os.path.join(self.STORAGE_DIR, f"{file_id}.dat")
        if os.path.exists(path):
            try:
                os.remove(path)
                return True
            except Exception:
                pass
        return False

    def create_evidence(self, data: dict) -> dict:
        """
        Record evidence item linked to CaseMasterID.
        Attempts Catalyst Data Store table first; gracefully persists to local manifest.
        """
        case_master_id = self._get_case_master_id(data.get("case_id", 1))
        file_id = str(data.get("file_id") or int(time.time() * 1000))
        evidence_mode = data.get("mode") or "document"  # "image" | "document" | "note"

        record = {
            "file_id": file_id,
            "case_id": case_master_id,
            "CaseMasterID": case_master_id,
            "file_name": data.get("file_name") or f"evidence_{file_id}",
            "file_type": data.get("file_type") or "application/octet-stream",
            "mode": evidence_mode,
            "size": data.get("size", 0),
            "note_text": data.get("note_text") or "",
            "collected_date": data.get("collected_date") or time.strftime("%Y-%m-%d %H:%M:%S"),
            "url": f"/api/v1/files/download?file_id={file_id}",
            "preview_url": f"/api/v1/files/preview?file_id={file_id}",
            "status": "Collected"
        }

        # 1. Try Catalyst Data Store insert
        try:
            res = self.catalyst_service.insert_row(self.TABLE_NAME, record)
            row = self._flatten_single(res, self.TABLE_NAME)
            if row and row.get("ROWID"):
                record["ROWID"] = row["ROWID"]
        except Exception as exc:
            logger.debug("Catalyst Data Store insert for Evidence table failed (using manifest): %s", exc)

        # 2. Persist to local JSON manifest for reliability & fast retrieval
        self._append_to_manifest(record)
        return record

    def get_by_file_id(self, file_id: str | int) -> Optional[dict]:
        """Lookup evidence metadata by file_id."""
        fid = str(file_id)
        # Check manifest first
        records = self._read_manifest()
        for r in records:
            if str(r.get("file_id")) == fid or str(r.get("ROWID")) == fid:
                return r

        # Fallback to ZCQL
        try:
            q = f"SELECT * FROM {self.TABLE_NAME} WHERE file_id = '{fid}' OR ROWID = {int(fid)} LIMIT 1"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                return self._flatten_single(rows[0], self.TABLE_NAME)
        except Exception:
            pass

        return None

    def list_by_case(self, case_id: int) -> list[dict]:
        """Retrieve all evidence catalog items linked to a given CaseMasterID."""
        cmid = self._get_case_master_id(case_id)

        # 1. Read from manifest
        manifest_items = [
            r for r in self._read_manifest()
            if r.get("case_id") == cmid or r.get("CaseMasterID") == cmid or r.get("case_id") == case_id
        ]

        # 2. Read from Catalyst Data Store if table exists
        try:
            q = f"SELECT * FROM {self.TABLE_NAME} WHERE CaseMasterID = {cmid} OR case_id = {cmid}"
            rows = self.catalyst_service.execute_query(q)
            db_items = self._flatten_rows(rows, self.TABLE_NAME)
            # Merge without duplicates by file_id
            seen_ids = {str(item.get("file_id")) for item in manifest_items}
            for d in db_items:
                fid = str(d.get("file_id"))
                if fid not in seen_ids:
                    manifest_items.append(d)
                    seen_ids.add(fid)
        except Exception:
            pass

        return manifest_items

    def delete_by_file_id(self, file_id: str | int) -> bool:
        """Delete evidence metadata and file bytes."""
        fid = str(file_id)
        self.delete_file_bytes(fid)

        # Remove from manifest
        records = self._read_manifest()
        new_records = [r for r in records if str(r.get("file_id")) != fid and str(r.get("ROWID")) != fid]
        self._write_manifest(new_records)

        # Remove from Catalyst table if exists
        try:
            q = f"SELECT ROWID FROM {self.TABLE_NAME} WHERE file_id = '{fid}' OR ROWID = {int(fid)} LIMIT 1"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                row_data = self._flatten_single(rows[0], self.TABLE_NAME)
                rowid = row_data.get("ROWID")
                if rowid:
                    self.catalyst_service.delete_row(self.TABLE_NAME, rowid)
        except Exception:
            pass

        return True

    def _manifest_path(self) -> str:
        return os.path.join(self.STORAGE_DIR, "manifest.json")

    def _read_manifest(self) -> list[dict]:
        path = self._manifest_path()
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _write_manifest(self, records: list[dict]) -> None:
        path = self._manifest_path()
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=2)
        except Exception as exc:
            logger.error("Failed to write evidence manifest: %s", exc)

    def _append_to_manifest(self, record: dict) -> None:
        records = self._read_manifest()
        # Update or append
        existing_idx = next((i for i, r in enumerate(records) if str(r.get("file_id")) == str(record.get("file_id"))), -1)
        if existing_idx >= 0:
            records[existing_idx] = record
        else:
            records.append(record)
        self._write_manifest(records)
