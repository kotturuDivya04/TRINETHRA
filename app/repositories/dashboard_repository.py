"""
Dashboard repository executing analytics aggregations via ZCQL.
Maps to Catalyst CaseMaster, CaseStatusMaster, and CaseCategory tables.
"""

from __future__ import annotations

from app.repositories.master_repository import BaseRepository


class DashboardRepository(BaseRepository):
    """Aggregates and compiles operational statistics from CaseMaster."""

    def _get_status_map(self) -> dict[int, str]:
        """Fetch CaseStatusID -> CaseStatusName mapping."""
        status_map: dict[int, str] = {}
        try:
            q = "SELECT CaseStatusMaster.CaseStatusID, CaseStatusMaster.CaseStatusName FROM CaseStatusMaster"
            raw = self.catalyst_service.execute_query(q)
            rows = self._flatten_rows(raw, "CaseStatusMaster")
            for r in rows:
                sid = r.get("CaseStatusID")
                sname = r.get("CaseStatusName")
                if sid is not None and sname:
                    status_map[int(sid)] = str(sname)
        except Exception:
            pass
        return status_map

    def _get_category_map(self) -> dict[int, str]:
        """Fetch CaseCategoryID -> LookupValue mapping."""
        cat_map: dict[int, str] = {}
        try:
            q = "SELECT CaseCategory.CaseCategoryID, CaseCategory.LookupValue FROM CaseCategory"
            raw = self.catalyst_service.execute_query(q)
            rows = self._flatten_rows(raw, "CaseCategory")
            for r in rows:
                cid = r.get("CaseCategoryID")
                cval = r.get("LookupValue")
                if cid is not None and cval:
                    cat_map[int(cid)] = str(cval)
        except Exception:
            pass
        return cat_map

    @staticmethod
    def _extract_count(data: dict, exclude_key: str = "") -> int:
        for k in ("COUNT(ROWID)", "count", "COUNT(CaseMaster.ROWID)", "ROWID"):
            if k in data and data[k] is not None:
                try:
                    return int(data[k])
                except (ValueError, TypeError):
                    pass
        for k, v in data.items():
            if k != exclude_key and v is not None:
                try:
                    return int(v)
                except (ValueError, TypeError):
                    pass
        return 0

    def get_aggregate_stats(self) -> dict:
        """Fetch general count details and trends for case records."""
        # 1. Total Case Counts
        total_q = "SELECT COUNT(CaseMaster.ROWID) FROM CaseMaster"
        total_res = self.catalyst_service.execute_query(total_q)
        total_cases = 0
        if total_res:
            inner = total_res[0].get("CaseMaster", total_res[0])
            total_cases = self._extract_count(inner)

        status_map = self._get_status_map()
        cat_map = self._get_category_map()

        # 2. Group by Status
        status_q = "SELECT CaseMaster.CaseStatusID, COUNT(CaseMaster.ROWID) FROM CaseMaster GROUP BY CaseMaster.CaseStatusID"
        status_raw = self.catalyst_service.execute_query(status_q)

        status_distribution = []
        under_investigation = 0
        chargesheeted = 0
        closed = 0

        for row in status_raw:
            data = row.get("CaseMaster", row)
            status_id_val = data.get("CaseStatusID")
            count_val = self._extract_count(data, exclude_key="CaseStatusID")

            try:
                sid_int = int(status_id_val) if status_id_val is not None else 0
            except (ValueError, TypeError):
                sid_int = 0

            status_name = status_map.get(sid_int, f"Status-{sid_int}" if sid_int else "Unknown")
            status_distribution.append({"status": status_name, "count": count_val})

            status_lower = status_name.lower()
            if "investigat" in status_lower or sid_int == 1:
                under_investigation += count_val
            elif "chargesheet" in status_lower or sid_int == 2:
                chargesheeted += count_val
            elif "close" in status_lower or sid_int == 3:
                closed += count_val

        # 3. Group by Crime Category
        crime_q = "SELECT CaseMaster.CaseCategoryID, COUNT(CaseMaster.ROWID) FROM CaseMaster GROUP BY CaseMaster.CaseCategoryID"
        crime_raw = self.catalyst_service.execute_query(crime_q)
        crime_type_distribution = []
        for row in crime_raw:
            data = row.get("CaseMaster", row)
            cat_id_val = data.get("CaseCategoryID")
            count_val = self._extract_count(data, exclude_key="CaseCategoryID")

            try:
                cid_int = int(cat_id_val) if cat_id_val is not None else 0
            except (ValueError, TypeError):
                cid_int = 0

            crime_val = cat_map.get(cid_int, f"Category-{cid_int}" if cid_int else "Other")
            crime_type_distribution.append({"crime_type": crime_val, "count": count_val})

        # 4. Monthly Trends (retrieve CrimeRegisteredDate list to aggregate in service layer)
        date_q = "SELECT CaseMaster.CrimeRegisteredDate FROM CaseMaster LIMIT 300"
        date_raw = self.catalyst_service.execute_query(date_q)
        dates_list = self._flatten_rows(date_raw, "CaseMaster")

        return {
            "total_cases": total_cases,
            "under_investigation_cases": under_investigation,
            "chargesheeted_cases": chargesheeted,
            "closed_cases": closed,
            "status_distribution": status_distribution,
            "crime_type_distribution": crime_type_distribution,
            "raw_registration_dates": [
                d.get("CrimeRegisteredDate") for d in dates_list if d.get("CrimeRegisteredDate")
            ],
        }
