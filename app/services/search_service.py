"""
Unified search service crossing database boundaries.
Maps to actual Catalyst CaseMaster, Accused, and Victim tables.
"""

from __future__ import annotations

from app.services.catalyst_service import CatalystService
from app.utils.sanitizer import sanitize_search_term


class SearchService:
    """Coordinates unified cross-entity search queries for investigation officers."""

    def __init__(self, catalyst_service: CatalystService) -> None:
        self.catalyst_service = catalyst_service

    def unified_search(self, query_string: str) -> dict:
        """
        Query CaseMaster, Accused, and Victim tables for matches against the query string.
        Returns grouped lists of matches for each entity type.
        """
        if not query_string or len(query_string.strip()) < 2:
            return {"cases": [], "accused": [], "victims": []}

        term = sanitize_search_term(query_string)

        # 1. Search Cases
        case_q = (
            f"SELECT CaseMaster.ROWID, CaseMaster.CaseMasterID, CaseMaster.CrimeNo, "
            f"CaseMaster.CaseNo, CaseMaster.BriefFacts, CaseMaster.CaseCategoryID, "
            f"CaseMaster.UnitID, CaseMaster.CaseStatusID "
            f"FROM CaseMaster WHERE CaseMaster.CrimeNo LIKE '{term}' "
            f"OR CaseMaster.CaseNo LIKE '{term}' "
            f"OR CaseMaster.BriefFacts LIKE '{term}' "
            f"LIMIT 30"
        )
        case_raw = self.catalyst_service.execute_query(case_q)
        cases = [row["CaseMaster"] for row in case_raw if "CaseMaster" in row]

        # 2. Search Accused
        accused_q = (
            f"SELECT Accused.ROWID, Accused.AccusedMasterID, Accused.AccusedName, "
            f"Accused.CaseMasterID, Accused.AgeYear, Accused.Gender "
            f"FROM Accused WHERE Accused.AccusedName LIKE '{term}' "
            f"LIMIT 30"
        )
        accused_raw = self.catalyst_service.execute_query(accused_q)
        accused = [row["Accused"] for row in accused_raw if "Accused" in row]

        # 3. Search Victims
        victim_q = (
            f"SELECT Victim.ROWID, Victim.VictimMasterID, Victim.VictimName, "
            f"Victim.CaseMasterID, Victim.AgeYear, Victim.Gender "
            f"FROM Victim WHERE Victim.VictimName LIKE '{term}' "
            f"LIMIT 30"
        )
        victim_raw = self.catalyst_service.execute_query(victim_q)
        victims = [row["Victim"] for row in victim_raw if "Victim" in row]

        # Standardise IDs to int for JSON formatting
        for c in cases:
            if "ROWID" in c and str(c["ROWID"]).isdigit():
                c["ROWID"] = int(c["ROWID"])
            if "CaseMasterID" in c and str(c["CaseMasterID"]).isdigit():
                c["CaseMasterID"] = int(c["CaseMasterID"])

        for a in accused:
            if "ROWID" in a and str(a["ROWID"]).isdigit():
                a["ROWID"] = int(a["ROWID"])
            if "CaseMasterID" in a and str(a["CaseMasterID"]).isdigit():
                a["CaseMasterID"] = int(a["CaseMasterID"])
            if "AccusedMasterID" in a and str(a["AccusedMasterID"]).isdigit():
                a["AccusedMasterID"] = int(a["AccusedMasterID"])

        for v in victims:
            if "ROWID" in v and str(v["ROWID"]).isdigit():
                v["ROWID"] = int(v["ROWID"])
            if "CaseMasterID" in v and str(v["CaseMasterID"]).isdigit():
                v["CaseMasterID"] = int(v["CaseMasterID"])
            if "VictimMasterID" in v and str(v["VictimMasterID"]).isdigit():
                v["VictimMasterID"] = int(v["VictimMasterID"])

        return {
            "cases": cases,
            "accused": accused,
            "victims": victims
        }
