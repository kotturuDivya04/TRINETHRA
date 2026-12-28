"""
CaseMaster repository handling case data operations.
"""

from __future__ import annotations

from typing import Optional
from app.repositories.master_repository import BaseRepository
from app.utils.sanitizer import sanitize_query_param


class CaseRepository(BaseRepository):
    """Encapsulates all ZCQL and Data Store operations for the CaseMaster table."""

    TABLE_NAME = "CaseMaster"

    def _get_next_case_master_id(self) -> int:
        """Find the max CaseMasterID in the database and increment it."""
        try:
            q = f"SELECT MAX(CaseMaster.CaseMasterID) FROM {self.TABLE_NAME}"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("CaseMaster", rows[0])
                val = list(data.values())[0] if data else None
                if val is not None:
                    return int(val) + 1
        except Exception:
            pass
        return 1001

    def create(self, data: dict) -> dict:
        """Insert a new CaseMaster record."""
        # Ensure CaseMasterID is populated if not passed
        case_master_id = data.get("CaseMasterID")
        if not case_master_id:
            case_master_id = self._get_next_case_master_id()

        insert_data = {
            "CaseMasterID": case_master_id,
            "CrimeNo": data.get("CrimeNo"),
            "CaseNo": data.get("CaseNo"),
            "CrimeRegisteredDate": data.get("CrimeRegisteredDate"),
            "UnitID": data.get("UnitID"),
            "CaseCategoryID": data.get("CaseCategoryID"),
            "GravityOffenceID": data.get("GravityOffenceID"),
            "CrimeMajorHeadID": data.get("CrimeMajorHeadID"),
            "CrimeMinorHeadID": data.get("CrimeMinorHeadID"),
            "CaseStatusID": data.get("CaseStatusID"),
        }

        # Optional columns
        for opt_key in ("EmployeeID", "IncidentFromDate", "IncidentToDate", "InfoReceivedUnitDate", "Latitude", "Longitude", "BriefFacts"):
            if opt_key in data and data[opt_key] is not None:
                insert_data[opt_key] = data[opt_key]

        res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def get_by_id(self, case_id: int) -> Optional[dict]:
        """
        Retrieve a case record by CaseMasterID or ROWID.
        Prioritizes CaseMasterID to preserve relational integrity.
        """
        # Try finding by CaseMasterID first
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE CaseMaster.CaseMasterID = {int(case_id)}"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)

        # Fallback to ROWID
        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, case_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def update(self, case_id: int, data: dict) -> dict:
        """Update an existing CaseMaster record."""
        # Look up existing row to determine exact ROWID
        existing = self.get_by_id(case_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Case with ID {case_id} not found")

        rowid = existing["ROWID"]
        update_data = {}
        valid_cols = (
            "CrimeNo", "CaseNo", "CrimeRegisteredDate", "EmployeeID", "UnitID",
            "CaseCategoryID", "GravityOffenceID", "CrimeMajorHeadID", "CrimeMinorHeadID",
            "CaseStatusID", "IncidentFromDate", "IncidentToDate", "InfoReceivedUnitDate",
            "Latitude", "Longitude", "BriefFacts"
        )
        for key in valid_cols:
            if key in data and data[key] is not None:
                update_data[key] = data[key]

        res = self.catalyst_service.update_row(self.TABLE_NAME, rowid, update_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def delete(self, case_id: int) -> bool:
        """Delete a CaseMaster record."""
        existing = self.get_by_id(case_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Case with ID {case_id} not found")
        rowid = existing["ROWID"]
        return self.catalyst_service.delete_row(self.TABLE_NAME, rowid)

    def list_cases(
        self,
        filters: dict,
        page: int = 1,
        limit: int = 10,
    ) -> tuple[list[dict], int]:
        """
        List cases with filters, pagination and count query.
        Returns a tuple of (list of cases, total matching count).
        """
        where_clauses = []

        if filters.get("UnitID"):
            where_clauses.append(f"CaseMaster.UnitID = {int(filters['UnitID'])}")

        if filters.get("CaseStatusID"):
            where_clauses.append(f"CaseMaster.CaseStatusID = {int(filters['CaseStatusID'])}")

        if filters.get("CaseCategoryID"):
            where_clauses.append(f"CaseMaster.CaseCategoryID = {int(filters['CaseCategoryID'])}")

        if filters.get("start_date"):
            start = sanitize_query_param(str(filters["start_date"]))
            where_clauses.append(f"CaseMaster.CrimeRegisteredDate >= '{start} 00:00:00'")

        if filters.get("end_date"):
            end = sanitize_query_param(str(filters["end_date"]))
            where_clauses.append(f"CaseMaster.CrimeRegisteredDate <= '{end} 23:59:59'")

        where_str = ""
        if where_clauses:
            where_str = " WHERE " + " AND ".join(where_clauses)

        # 1. Total count query
        count_query = f"SELECT COUNT(CaseMaster.ROWID) FROM {self.TABLE_NAME}{where_str}"
        count_result = self.catalyst_service.execute_query(count_query)
        total = 0
        if count_result:
            count_data = count_result[0].get("CaseMaster", count_result[0])
            total = int(list(count_data.values())[0])

        # 2. Paginated rows query
        offset = (page - 1) * limit
        data_query = (
            f"SELECT CaseMaster.ROWID, CaseMaster.CaseMasterID, CaseMaster.CrimeNo, "
            f"CaseMaster.CaseNo, CaseMaster.CrimeRegisteredDate, CaseMaster.EmployeeID, "
            f"CaseMaster.UnitID, CaseMaster.CaseCategoryID, CaseMaster.GravityOffenceID, "
            f"CaseMaster.CrimeMajorHeadID, CaseMaster.CrimeMinorHeadID, CaseMaster.CaseStatusID, "
            f"CaseMaster.IncidentFromDate, CaseMaster.IncidentToDate, CaseMaster.InfoReceivedUnitDate, "
            f"CaseMaster.Latitude, CaseMaster.Longitude, CaseMaster.BriefFacts, "
            f"CaseMaster.CREATEDTIME, CaseMaster.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME}{where_str} "
            f"LIMIT {limit} OFFSET {offset}"
        )
        raw_rows = self.catalyst_service.execute_query(data_query)
        cases = self._flatten_rows(raw_rows, self.TABLE_NAME)

        return cases, total
