"""
Network repository compiling node-link connection maps.
Maps to Catalyst Accused, Victim, CaseMaster, and CriminalRelation tables.
"""

from __future__ import annotations

from app.repositories.master_repository import BaseRepository
from app.utils.sanitizer import sanitize_query_param


class NetworkRepository(BaseRepository):
    """Compiles connection maps linking suspects, victims, and cases."""

    def get_accused_networks(self, accused_id: int) -> dict:
        """
        Retrieves all accused, cases, and victim connections associated with
        an accused's criminal record.
        """
        # 1. Fetch target accused record by AccusedMasterID or ROWID
        target_q = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.AccusedName, Accused.CaseMasterID "
            f"FROM Accused WHERE Accused.AccusedMasterID = {int(accused_id)} OR Accused.ROWID = {int(accused_id)}"
        )
        accused_raw = self.catalyst_service.execute_query(target_q)
        accused_rows = self._flatten_rows(accused_raw, "Accused")
        if not accused_rows:
            return {"nodes": [], "edges": []}

        target = accused_rows[0]
        target_name = sanitize_query_param(target.get("AccusedName", ""))

        # 2. Find all cases this suspect is involved in (by name or direct CaseMasterID)
        case_ids: set[int] = set()
        if target.get("CaseMasterID"):
            try:
                case_ids.add(int(target["CaseMasterID"]))
            except (ValueError, TypeError):
                pass

        if target_name:
            cases_linked_q = f"SELECT Accused.CaseMasterID, Accused.AccusedMasterID FROM Accused WHERE Accused.AccusedName = '{target_name}'"
            cases_raw = self.catalyst_service.execute_query(cases_linked_q)
            cases_rows = self._flatten_rows(cases_raw, "Accused")
            for row in cases_rows:
                cid = row.get("CaseMasterID")
                if cid:
                    try:
                        case_ids.add(int(cid))
                    except (ValueError, TypeError):
                        pass

        if not case_ids:
            return {
                "target_accused": target,
                "linked_cases": [],
                "all_accused": [target],
                "all_victims": [],
            }

        case_ids_str = ", ".join(map(str, case_ids))

        # 3. Retrieve all Accused associated with these cases
        co_accused_q = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.AccusedName, "
            f"Accused.CaseMasterID, Accused.AgeYear, Accused.Gender "
            f"FROM Accused WHERE Accused.CaseMasterID IN ({case_ids_str})"
        )
        co_accused_raw = self.catalyst_service.execute_query(co_accused_q)
        co_accused_rows = self._flatten_rows(co_accused_raw, "Accused")

        # 4. Retrieve all Victims associated with these cases
        victims_q = (
            f"SELECT Victim.ROWID, Victim.VictimMasterID, Victim.VictimName, "
            f"Victim.CaseMasterID, Victim.AgeYear, Victim.Gender "
            f"FROM Victim WHERE Victim.CaseMasterID IN ({case_ids_str})"
        )
        victims_raw = self.catalyst_service.execute_query(victims_q)
        victims_rows = self._flatten_rows(victims_raw, "Victim")

        # 5. Retrieve case metadata
        case_details_q = (
            f"SELECT CaseMaster.ROWID, CaseMaster.CaseMasterID, CaseMaster.CrimeNo, "
            f"CaseMaster.CaseNo, CaseMaster.CaseCategoryID "
            f"FROM CaseMaster WHERE CaseMaster.CaseMasterID IN ({case_ids_str})"
        )
        case_details_raw = self.catalyst_service.execute_query(case_details_q)
        case_rows = self._flatten_rows(case_details_raw, "CaseMaster")

        return {
            "target_accused": target,
            "linked_cases": case_rows,
            "all_accused": co_accused_rows,
            "all_victims": victims_rows,
        }
