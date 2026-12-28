"""
Base Repository and Master Data lookups.
Handles raw Zoho ZCQL response flattening and generic CRUD operations.
"""

from __future__ import annotations

from typing import Any, Optional
from app.services.catalyst_service import CatalystService


class BaseRepository:
    """Base class for all Zoho Catalyst repositories."""

    def __init__(self, catalyst_service: CatalystService) -> None:
        self.catalyst_service = catalyst_service

    def _flatten_rows(self, raw_rows: list[dict], table_name: str) -> list[dict]:
        """
        Flattens ZCQL nested response structure:
        From: [{"CaseMaster": {"ROWID": "123", "CrimeNo": "HAV/1"}}]
        To:   [{"ROWID": 123, "CrimeNo": "HAV/1"}]
        """
        flattened = []
        for row in raw_rows:
            table_data = row.get(table_name)
            if table_data is not None:
                row_copy = dict(table_data)
                self._normalize_row(row_copy)
                flattened.append(row_copy)
            else:
                row_copy = dict(row)
                self._normalize_row(row_copy)
                flattened.append(row_copy)
        return flattened

    def _flatten_single(self, raw_row: dict, table_name: str) -> dict:
        """Flattens a single ZCQL or Data Store row dictionary."""
        table_data = raw_row.get(table_name)
        if table_data is not None:
            row_copy = dict(table_data)
        else:
            row_copy = dict(raw_row)
        self._normalize_row(row_copy)
        return row_copy

    @staticmethod
    def _normalize_row(row: dict) -> None:
        """Standardizes ROWID and timestamp fields."""
        if "ROWID" in row:
            try:
                row["ROWID"] = int(row["ROWID"])
            except (ValueError, TypeError):
                pass
        if "CREATEDTIME" in row:
            row["created_at"] = str(row.pop("CREATEDTIME"))
        elif "created_at" in row:
            row["created_at"] = str(row["created_at"])
        else:
            row["created_at"] = ""

        if "MODIFIEDTIME" in row:
            row["updated_at"] = str(row.pop("MODIFIEDTIME"))
        elif "updated_at" in row and row["updated_at"] is not None:
            row["updated_at"] = str(row["updated_at"])


class MasterRepository(BaseRepository):
    """Handles lookups for static state/district/station directories."""

    def get_districts(self) -> list[dict]:
        """Fetch all registered districts for filtering dropdowns."""
        query = "SELECT District.ROWID, District.DistrictID, District.DistrictName FROM District ORDER BY District.DistrictName ASC"
        raw = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw, "District")

    def get_units(self, district_id: Optional[int] = None) -> list[dict]:
        """Fetch all police units, optionally filtered by district."""
        if district_id:
            query = f"SELECT Unit.ROWID, Unit.UnitID, Unit.UnitName FROM Unit WHERE Unit.DistrictID = {int(district_id)} ORDER BY Unit.UnitName ASC"
        else:
            query = "SELECT Unit.ROWID, Unit.UnitID, Unit.UnitName FROM Unit ORDER BY Unit.UnitName ASC"
        raw = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw, "Unit")
