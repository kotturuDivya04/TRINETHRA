"""
Complainant repository handling complainant data operations.
Maps to Catalyst ComplainantDetails table.
"""

from __future__ import annotations

from typing import Optional
from app.repositories.master_repository import BaseRepository


class ComplainantRepository(BaseRepository):
    """Encapsulates all ZCQL and Data Store operations for the ComplainantDetails table."""

    TABLE_NAME = "ComplainantDetails"

    def _get_next_id(self) -> int:
        """Find max ComplainantID and increment."""
        try:
            q = f"SELECT MAX(ComplainantDetails.ComplainantID) FROM {self.TABLE_NAME}"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("ComplainantDetails", rows[0])
                val = list(data.values())[0] if data else None
                if val is not None:
                    return int(val) + 1
        except Exception:
            pass
        return 1001

    def create(self, data: dict) -> dict:
        """Insert a new ComplainantDetails record."""
        comp_id = data.get("ComplainantID")
        if not comp_id:
            comp_id = self._get_next_id()

        insert_data = {
            "ComplainantID": comp_id,
            "CaseMasterID": int(data.get("CaseMasterID")),
            "ComplainantName": data.get("ComplainantName"),
        }
        for opt in ("AgeYear", "Occupation", "Religion", "Caste", "Gender"):
            if opt in data and data[opt] is not None:
                insert_data[opt] = data[opt]

        res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def get_by_id(self, complainant_id: int) -> Optional[dict]:
        """Retrieve a complainant record by ComplainantID or ROWID."""
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE ComplainantDetails.ComplainantID = {int(complainant_id)}"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)

        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, complainant_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def update(self, complainant_id: int, data: dict) -> dict:
        """Update an existing ComplainantDetails record."""
        existing = self.get_by_id(complainant_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Complainant with ID {complainant_id} not found")

        rowid = existing["ROWID"]
        update_data = {}
        for key in ("ComplainantName", "AgeYear", "Occupation", "Religion", "Caste", "Gender"):
            if key in data and data[key] is not None:
                update_data[key] = data[key]

        res = self.catalyst_service.update_row(self.TABLE_NAME, rowid, update_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def delete(self, complainant_id: int) -> bool:
        """Delete a ComplainantDetails record."""
        existing = self.get_by_id(complainant_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Complainant with ID {complainant_id} not found")
        rowid = existing["ROWID"]
        return self.catalyst_service.delete_row(self.TABLE_NAME, rowid)

    def list_all(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """List all complainants."""
        query = (
            f"SELECT ComplainantDetails.ROWID, ComplainantDetails.ComplainantID, "
            f"ComplainantDetails.CaseMasterID, ComplainantDetails.ComplainantName, "
            f"ComplainantDetails.AgeYear, ComplainantDetails.Occupation, "
            f"ComplainantDetails.Religion, ComplainantDetails.Caste, "
            f"ComplainantDetails.Gender, ComplainantDetails.CREATEDTIME, ComplainantDetails.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} LIMIT {limit} OFFSET {offset}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)

    def list_by_case(self, case_id: int) -> list[dict]:
        """List all complainants associated with a specific CaseMasterID."""
        query = (
            f"SELECT ComplainantDetails.ROWID, ComplainantDetails.ComplainantID, "
            f"ComplainantDetails.CaseMasterID, ComplainantDetails.ComplainantName, "
            f"ComplainantDetails.AgeYear, ComplainantDetails.Occupation, "
            f"ComplainantDetails.Religion, ComplainantDetails.Caste, "
            f"ComplainantDetails.Gender, ComplainantDetails.CREATEDTIME, ComplainantDetails.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} WHERE ComplainantDetails.CaseMasterID = {int(case_id)}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)
