"""
High-level Catalyst Data Store & File Store operations.

This is the ONLY module that speaks directly to the Catalyst SDK.
Repositories call into this service; nothing above should touch the SDK.
"""

from __future__ import annotations

import io
import tempfile
from typing import Any

from app.catalyst_client import CatalystClient
from app.exceptions.handler import CatalystException, NotFoundException
from app.logging.config import get_logger

logger = get_logger(__name__)


class CatalystService:
    """Wraps CatalystClient with high-level, exception-safe methods."""

    def __init__(self, client: CatalystClient, request: Any = None) -> None:
        self._client = client
        self._request = request

    # ── ZCQL ─────────────────────────────────────────────────────────────

    def execute_query(self, query: str) -> list[dict]:
        """Run a ZCQL SELECT query and return the result rows."""
        try:
            zcql = self._client.get_zcql(self._request)
            result = zcql.execute_query(query)
            logger.debug("ZCQL executed: %s  → %d rows", query[:120], len(result) if result else 0)
            return result if result else []
        except Exception as exc:
            logger.error("ZCQL query failed: %s – %s", query[:120], exc)
            raise CatalystException(f"Database query failed: {exc}") from exc

    # ── Data Store CRUD ──────────────────────────────────────────────────

    def get_row(self, table_name: str, row_id: int | str) -> dict:
        """Fetch a single row by ROWID."""
        try:
            table = self._client.get_datastore(self._request).table(table_name)
            row = table.get_row(row_id)
            if row is None:
                raise NotFoundException(f"{table_name} row {row_id} not found")
            return row
        except NotFoundException:
            raise
        except Exception as exc:
            logger.error("get_row(%s, %s) failed: %s", table_name, row_id, exc)
            raise CatalystException(f"Failed to fetch row: {exc}") from exc

    def insert_row(self, table_name: str, data: dict) -> dict:
        """Insert a new row into *table_name*."""
        try:
            table = self._client.get_datastore(self._request).table(table_name)
            result = table.insert_row(data)
            logger.info("Inserted row into %s", table_name)
            return result
        except Exception as exc:
            logger.error("insert_row(%s) failed: %s", table_name, exc)
            raise CatalystException(f"Failed to insert row: {exc}") from exc

    def update_row(self, table_name: str, row_id: int | str, data: dict) -> dict:
        """Update an existing row identified by ROWID."""
        try:
            update_payload = dict(data)
            update_payload["ROWID"] = str(row_id)
            table = self._client.get_datastore(self._request).table(table_name)
            result = table.update_row(update_payload)
            logger.info("Updated row %s in %s", row_id, table_name)
            return result
        except Exception as exc:
            logger.error("update_row(%s, %s) failed: %s", table_name, row_id, exc)
            raise CatalystException(f"Failed to update row: {exc}") from exc

    def delete_row(self, table_name: str, row_id: int | str) -> bool:
        """Delete a row by ROWID. Returns ``True`` on success."""
        try:
            table = self._client.get_datastore(self._request).table(table_name)
            table.delete_row(row_id)
            logger.info("Deleted row %s from %s", row_id, table_name)
            return True
        except Exception as exc:
            logger.error("delete_row(%s, %s) failed: %s", table_name, row_id, exc)
            raise CatalystException(f"Failed to delete row: {exc}") from exc

    # ── File Store ───────────────────────────────────────────────────────

    def upload_file(self, folder_id: int | str, file_name: str, file_content: bytes) -> dict[str, Any]:
        """Upload a file to Catalyst File Store."""
        tmp_file = None
        try:
            # Zoho Catalyst SDK Folder.upload_file requires BufferedReader
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp.write(file_content)
                tmp_file = tmp.name

            folder = self._client.get_filestore(self._request).folder(folder_id)
            with open(tmp_file, "rb") as file_reader:
                result = folder.upload_file(file_name, file_reader)
            logger.info("Uploaded file '%s' to folder %s", file_name, folder_id)
            return result
        except Exception as exc:
            logger.error("upload_file failed: %s", exc)
            raise CatalystException(f"Failed to upload file: {exc}") from exc
        finally:
            if tmp_file:
                try:
                    import os
                    os.remove(tmp_file)
                except Exception:
                    pass

    def download_file(self, folder_id: int | str, file_id: int | str) -> bytes:
        """Download a file from Catalyst File Store."""
        try:
            folder = self._client.get_filestore(self._request).folder(folder_id)
            content = folder.download_file(file_id)
            logger.info("Downloaded file %s from folder %s", file_id, folder_id)
            return content
        except Exception as exc:
            logger.error("download_file(%s, %s) failed: %s", folder_id, file_id, exc)
            raise CatalystException(f"Failed to download file: {exc}") from exc

    def delete_file(self, folder_id: int | str, file_id: int | str) -> bool:
        """Delete a file from Catalyst File Store."""
        try:
            folder = self._client.get_filestore(self._request).folder(folder_id)
            folder.delete_file(file_id)
            logger.info("Deleted file %s from folder %s", file_id, folder_id)
            return True
        except Exception as exc:
            logger.error("delete_file(%s, %s) failed: %s", folder_id, file_id, exc)
            raise CatalystException(f"Failed to delete file: {exc}") from exc
