"""
Accused repository handling accused data operations.
Maps to Catalyst Accused table.
"""

from __future__ import annotations

from typing import Optional
from app.repositories.master_repository import BaseRepository
from app.utils.sanitizer import sanitize_search_term


class AccusedRepository(BaseRepository):
    """Encapsulates all ZCQL and Data Store operations for the Accused table."""

    TABLE_NAME = "Accused"

    def _get_next_id(self) -> int:
        """Find max AccusedMasterID and increment."""
        try:
            q = f"SELECT MAX(Accused.AccusedMasterID) FROM {self.TABLE_NAME}"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("Accused", rows[0])
                val = list(data.values())[0] if data else None
                if val is not None:
                    return int(val) + 1
        except Exception:
            pass
        return 1001

    def create(self, data: dict) -> dict:
        """Insert a new Accused record."""
        acc_id = data.get("AccusedMasterID")
        if not acc_id:
            acc_id = self._get_next_id()

        insert_data = {
            "AccusedMasterID": acc_id,
            "CaseMasterID": int(data.get("CaseMasterID")),
            "AccusedName": data.get("AccusedName"),
        }
        for opt in ("AgeYear", "Gender", "PersonID"):
            if opt in data and data[opt] is not None:
                insert_data[opt] = data[opt]

        res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def get_by_id(self, accused_id: int) -> Optional[dict]:
        """Retrieve an accused record by AccusedMasterID or ROWID."""
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE Accused.AccusedMasterID = {int(accused_id)}"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)

        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, accused_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def update(self, accused_id: int, data: dict) -> dict:
        """Update an existing Accused record."""
        existing = self.get_by_id(accused_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Accused with ID {accused_id} not found")

        rowid = existing["ROWID"]
        update_data = {}
        for key in ("AccusedName", "AgeYear", "Gender", "PersonID"):
            if key in data and data[key] is not None:
                update_data[key] = data[key]

        res = self.catalyst_service.update_row(self.TABLE_NAME, rowid, update_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def delete(self, accused_id: int) -> bool:
        """Delete an Accused record."""
        existing = self.get_by_id(accused_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Accused with ID {accused_id} not found")
        rowid = existing["ROWID"]
        return self.catalyst_service.delete_row(self.TABLE_NAME, rowid)

    def list_all(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """List all accused persons."""
        query = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.CaseMasterID, "
            f"Accused.AccusedName, Accused.AgeYear, Accused.Gender, Accused.PersonID, "
            f"Accused.CREATEDTIME, Accused.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} LIMIT {limit} OFFSET {offset}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)

    def list_by_case(self, case_id: int) -> list[dict]:
        """List all accused associated with a specific CaseMasterID."""
        query = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.CaseMasterID, "
            f"Accused.AccusedName, Accused.AgeYear, Accused.Gender, Accused.PersonID, "
            f"Accused.CREATEDTIME, Accused.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} WHERE Accused.CaseMasterID = {int(case_id)}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)

    def search_by_name(self, name: str) -> list[dict]:
        """Perform partial match lookup on accused name."""
        term = sanitize_search_term(name)
        query = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.CaseMasterID, "
            f"Accused.AccusedName, Accused.AgeYear, Accused.Gender, Accused.PersonID "
            f"FROM {self.TABLE_NAME} WHERE Accused.AccusedName LIKE '{term}'"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)

    def search_by_alias(self, alias: str) -> list[dict]:
        """Lookup by name/alias (Accused table stores AccusedName)."""
        return self.search_by_name(alias)
