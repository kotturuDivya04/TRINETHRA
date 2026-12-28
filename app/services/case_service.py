"""
Case management service orchestrating case database entities.
"""

from __future__ import annotations

from typing import Optional
from app.exceptions.handler import NotFoundException
from app.repositories.case_repository import CaseRepository
from app.repositories.victim_repository import VictimRepository
from app.repositories.accused_repository import AccusedRepository
from app.repositories.complainant_repository import ComplainantRepository


class CaseService:
    """Orchestrates case records, registrations, and sub-entity CRUD transactions."""

    def __init__(
        self,
        case_repo: CaseRepository,
        victim_repo: VictimRepository,
        accused_repo: AccusedRepository,
        complainant_repo: ComplainantRepository,
    ) -> None:
        self.case_repo = case_repo
        self.victim_repo = victim_repo
        self.accused_repo = accused_repo
        self.complainant_repo = complainant_repo

    def register_case(
        self,
        case_data: dict,
        complainant: Optional[dict] = None,
        victims: Optional[list[dict]] = None,
        accused_list: Optional[list[dict]] = None,
    ) -> dict:
        """
        Registers a new case (FIR) and inserts associated complainant,
        victims, and accused records using case ID linkage.
        """
        # 1. Create main CaseMaster row
        case = self.case_repo.create(case_data)
        case_master_id = case.get("CaseMasterID") or case.get("ROWID")

        # 2. Add complainant if provided
        complainant_res = None
        if complainant:
            complainant["CaseMasterID"] = case_master_id
            complainant_res = self.complainant_repo.create(complainant)

        # 3. Add victims if provided
        victims_res = []
        if victims:
            for vic in victims:
                vic["CaseMasterID"] = case_master_id
                victims_res.append(self.victim_repo.create(vic))

        # 4. Add accused suspects if provided
        accused_res = []
        if accused_list:
            for acc in accused_list:
                acc["CaseMasterID"] = case_master_id
                accused_res.append(self.accused_repo.create(acc))

        return {
            "case": case,
            "complainant": complainant_res,
            "victims": victims_res,
            "accused": accused_res,
        }

    def get_case_by_id(self, case_id: int) -> dict:
        """Fetch a full case record combined with all related victims, accused, and complainants."""
        case = self.case_repo.get_by_id(case_id)
        if not case:
            raise NotFoundException(f"Case with ID {case_id} not found")

        lookup_id = case.get("CaseMasterID") or case_id

        # Fetch associated listings
        complainants = self.complainant_repo.list_by_case(lookup_id)
        victims = self.victim_repo.list_by_case(lookup_id)
        accused = self.accused_repo.list_by_case(lookup_id)

        return {
            "case": case,
            "complainants": complainants,
            "victims": victims,
            "accused": accused,
        }

    def update_case(self, case_id: int, case_data: dict) -> dict:
        """Update case details (e.g. status or description updates)."""
        case = self.case_repo.get_by_id(case_id)
        if not case:
            raise NotFoundException(f"Case with ID {case_id} not found")
        return self.case_repo.update(case_id, case_data)

    def delete_case(self, case_id: int) -> bool:
        """Delete case record."""
        case = self.case_repo.get_by_id(case_id)
        if not case:
            raise NotFoundException(f"Case with ID {case_id} not found")
        return self.case_repo.delete(case_id)

    def list_cases(self, filters: dict, page: int = 1, limit: int = 10) -> tuple[list[dict], int]:
        """Query paginated list of cases with dynamic filter criteria."""
        return self.case_repo.list_cases(filters, page, limit)
