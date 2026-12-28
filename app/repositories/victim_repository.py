"""
Victim repository handling victim data operations.
Maps to Catalyst Victim table.
"""

from __future__ import annotations

from typing import Optional
from app.repositories.master_repository import BaseRepository


class VictimRepository(BaseRepository):
    """Encapsulates all ZCQL and Data Store operations for the Victim table."""

    TABLE_NAME = "Victim"

    def _get_next_id(self) -> int:
        """Find max VictimMasterID and increment."""
        try:
            q = f"SELECT MAX(Victim.VictimMasterID) FROM {self.TABLE_NAME}"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("Victim", rows[0])
                val = list(data.values())[0] if data else None
                if val is not None:
                    return int(val) + 1
        except Exception:
            pass
        return 1001

    def create(self, data: dict) -> dict:
        """Insert a new Victim record."""
        vic_id = data.get("VictimMasterID")
        if not vic_id:
            vic_id = self._get_next_id()

        insert_data = {
            "VictimMasterID": vic_id,
            "CaseMasterID": int(data.get("CaseMasterID")),
            "VictimName": data.get("VictimName"),
        }
        for opt in ("AgeYear", "Gender"):
            if opt in data and data[opt] is not None:
                insert_data[opt] = data[opt]

        res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def get_by_id(self, victim_id: int) -> Optional[dict]:
        """Retrieve a victim record by VictimMasterID or ROWID."""
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE Victim.VictimMasterID = {int(victim_id)}"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)

        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, victim_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def update(self, victim_id: int, data: dict) -> dict:
        """Update an existing Victim record."""
        existing = self.get_by_id(victim_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Victim with ID {victim_id} not found")

        rowid = existing["ROWID"]
        update_data = {}
        for key in ("VictimName", "AgeYear", "Gender"):
            if key in data and data[key] is not None:
                update_data[key] = data[key]

        res = self.catalyst_service.update_row(self.TABLE_NAME, rowid, update_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def delete(self, victim_id: int) -> bool:
        """Delete a Victim record."""
        existing = self.get_by_id(victim_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Victim with ID {victim_id} not found")
        rowid = existing["ROWID"]
        return self.catalyst_service.delete_row(self.TABLE_NAME, rowid)

    def list_all(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """List all victims."""
        query = (
            f"SELECT Victim.ROWID, Victim.VictimMasterID, Victim.CaseMasterID, "
            f"Victim.VictimName, Victim.AgeYear, Victim.Gender, "
            f"Victim.CREATEDTIME, Victim.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} LIMIT {limit} OFFSET {offset}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)

    def list_by_case(self, case_id: int) -> list[dict]:
        """List all victims associated with a specific CaseMasterID."""
        query = (
            f"SELECT Victim.ROWID, Victim.VictimMasterID, Victim.CaseMasterID, "
            f"Victim.VictimName, Victim.AgeYear, Victim.Gender, "
            f"Victim.CREATEDTIME, Victim.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} WHERE Victim.CaseMasterID = {int(case_id)}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)
