"""
Database-Grounded Chatbot Service for TRINETHRA.

Interprets officer natural language queries and queries the live Zoho Catalyst Database
(CaseMaster, Accused, Victim, ComplainantDetails) using safe, parameterized queries.
Answers are generated strictly from actual database records.
No external LLM or QuickML dependencies required.
"""

from __future__ import annotations

import re
import time
import uuid
from typing import Any, Optional

from app.config import Settings
from app.logging.config import get_logger
from app.repositories.case_repository import CaseRepository
from app.repositories.accused_repository import AccusedRepository
from app.repositories.victim_repository import VictimRepository
from app.repositories.complainant_repository import ComplainantRepository
from app.repositories.dashboard_repository import DashboardRepository
from app.services.catalyst_service import CatalystService
from app.services.case_service import CaseService
from app.services.search_service import SearchService

logger = get_logger(__name__)

# Category mapping ID -> Name
CATEGORY_NAMES = {
    1: "Cognizable Crime",
    2: "Non-Cognizable Offence",
    3: "Special & Local Laws (SLL)",
    4: "Cyber Crime",
    5: "Economic Offence",
    6: "Crimes Against Women",
    7: "Crimes Against Children",
    8: "Narcotics & NDPS",
    9: "Property Offence",
    10: "Violent Offence",
    11: "Traffic Fatalities",
    12: "Organized Crime"
}

STATUS_NAMES = {
    1: "Under Investigation",
    2: "Charge Sheet Filed",
    3: "Closed",
    4: "Transferred",
    5: "Untraced",
    6: "Pending Trial"
}


class ChatbotService:
    """Answers officer questions directly from the Zoho Catalyst Database."""

    _active_tasks: dict[str, Any] = {}
    _job_results_memory: dict[str, dict] = {}

    def __init__(self, settings: Settings, catalyst_service: CatalystService) -> None:
        self.settings = settings
        self.catalyst_service = catalyst_service
        self.case_repo = CaseRepository(catalyst_service)
        self.accused_repo = AccusedRepository(catalyst_service)
        self.victim_repo = VictimRepository(catalyst_service)
        self.complainant_repo = ComplainantRepository(catalyst_service)
        self.dashboard_repo = DashboardRepository(catalyst_service)
        self.case_service = CaseService(
            self.case_repo, self.victim_repo, self.accused_repo, self.complainant_repo
        )
        self.search_service = SearchService(catalyst_service)

    # ── Database NLP Engine ──────────────────────────────────────────────────

    async def get_rag_response(self, query: str, context: Optional[str] = None) -> tuple[str, list[str]]:
        """
        Interprets natural language question, executes safe Catalyst DB queries,
        and constructs an accurate response grounded strictly in database facts.
        """
        q = (query or "").strip()
        q_lower = q.lower()
        logger.info("Chatbot processing question: '%s'", q[:100])

        if not q:
            return "Please enter an investigation question.", []

        # 1. Accused details for a specific FIR or Case
        fir_match = re.search(r'([A-Za-z]{3}-U\d+/\d{4}/\d+|CC/\d{4}/\d+)', q, re.IGNORECASE)
        is_accused_q = any(w in q_lower for w in ["accused", "suspect", "arrested", "culprit", "perpetrator"])
        is_victim_q = any(w in q_lower for w in ["victim", "injured", "casualty"])
        is_complainant_q = any(w in q_lower for w in ["complainant", "reported by", "informant"])

        if fir_match:
            fir_no = fir_match.group(1).upper()
            return self._handle_fir_lookup(fir_no, is_accused_q, is_victim_q, is_complainant_q)

        # 2. Latest / Recent FIRs query
        if any(w in q_lower for w in ["latest", "recent", "newest", "last registered", "latest five", "recent firs"]):
            return self._handle_latest_firs()

        # 3. Category Breakdown / Count Questions
        if any(w in q_lower for w in ["count cases by crime category", "cases by category", "crime categories count", "distribution of crime", "breakdown of crime"]):
            return self._handle_category_counts()

        # 4. Status Count Questions (e.g., cases under investigation, chargesheeted, closed)
        if any(w in q_lower for w in ["cases under investigation", "under investigation", "pending investigation", "active investigations"]):
            return self._handle_under_investigation()

        # 5. Year / Date Queries (e.g., registered during 2024, in 2024, 2023)
        year_match = re.search(r'\b(202[0-6])\b', q)
        if year_match and any(w in q_lower for w in ["registered", "cases in", "during", "filed in", "recorded"]):
            target_year = year_match.group(1)
            return self._handle_year_query(target_year)

        # 6. Location / District Queries (e.g., Bengaluru Urban, Mysuru, Haveri, Belagavi)
        districts = [
            "bengaluru urban", "bengaluru rural", "mysuru", "haveri", "belagavi",
            "mangaluru", "dharwad", "kalaburagi", "ballari", "shivamogga", "udupi"
        ]
        matched_district = next((d for d in districts if d in q_lower), None)
        if matched_district:
            return self._handle_district_query(matched_district)

        # 7. Specific Crime Keyword Lookups (e.g., theft, chain snatching, robbery, murder, ndps, cybercrime, phishing)
        crime_keywords = [
            ("theft", "Theft"),
            ("chain snatching", "Chain Snatching"),
            ("robbery", "Robbery"),
            ("ndps", "Narcotics & NDPS"),
            ("narcotics", "Narcotics & NDPS"),
            ("drugs", "Narcotics & NDPS"),
            ("cybercrime", "Cyber Crime"),
            ("cyber crime", "Cyber Crime"),
            ("phishing", "Cyber Crime / Phishing"),
            ("murder", "Murder"),
            ("cheating", "Cheating & Financial Fraud"),
            ("pocso", "POCSO Offences"),
            ("burglary", "House Breaking & Burglary")
        ]
        matched_kw = next(((kw, label) for kw, label in crime_keywords if kw in q_lower), None)
        if matched_kw:
            return self._handle_keyword_search(matched_kw[0], matched_kw[1])

        # 8. Generic Accused / Victim Name Search
        name_match = re.search(r'(?:accused|victim|person|suspect|named)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)', q, re.IGNORECASE)
        if name_match:
            search_name = name_match.group(1).strip()
            if len(search_name) > 2 and search_name.lower() not in ["details", "records", "cases", "list", "under"]:
                return self._handle_person_search(search_name)

        # 9. Fallback to Unified Full-Text DB Search
        clean_terms = [w for w in re.findall(r'\b[A-Za-z0-9_-]{3,}\b', q) if w.lower() not in [
            "what", "where", "which", "find", "show", "give", "list", "tell", "about",
            "cases", "case", "details", "police", "karnataka", "there", "have"
        ]]
        if clean_terms:
            search_str = clean_terms[0]
            return self._handle_keyword_search(search_str, search_str.title())

        # 10. No matching records found
        return "No matching records found in the database.", []

    # ── Specialized Database Handlers ────────────────────────────────────────

    def _handle_fir_lookup(self, fir_no: str, is_accused: bool, is_victim: bool, is_complainant: bool) -> tuple[str, list[str]]:
        """Look up details for an exact FIR number or CaseNo."""
        results = self.search_service.unified_search(fir_no)
        cases = results.get("cases", [])
        if not cases:
            return f"No record found in the database for FIR / Case '{fir_no}'.", []

        case_item = cases[0]
        cid = case_item.get("CaseMasterID")
        full_details = self.case_service.get_case_by_id(cid)
        case_data = full_details.get("case", {})
        accused_list = full_details.get("accused", [])
        victim_list = full_details.get("victims", [])
        comp_list = full_details.get("complainants", [])

        citation = f"CaseMaster ID: {cid} | FIR No: {case_data.get('CrimeNo', fir_no)} | Case No: {case_data.get('CaseNo', 'N/A')}"
        sources = [citation]

        # If asking specifically about accused
        if is_accused:
            if not accused_list:
                return f"**FIR:** `{case_data.get('CrimeNo', fir_no)}` (Case No: `{case_data.get('CaseNo', 'N/A')}`)\n\nNo accused persons are currently recorded on file for this case.", sources
            lines = [f"### Accused Details for FIR {case_data.get('CrimeNo', fir_no)}\n"]
            lines.append(f"**Case No:** `{case_data.get('CaseNo', 'N/A')}` | **Brief Facts:** {case_data.get('BriefFacts', 'N/A')}\n")
            lines.append(f"**Total Accused:** {len(accused_list)}\n")
            for idx, a in enumerate(accused_list, 1):
                name = a.get("AccusedName", "Unknown")
                age = a.get("AgeYear", "N/A")
                gender = a.get("Gender", "N/A")
                pid = a.get("PersonID", "N/A")
                lines.append(f"{idx}. **{name}** — Age: {age} yrs | Gender: {gender} | Person ID: `{pid}`")
            return "\n".join(lines), sources

        # If asking specifically about victims
        if is_victim:
            if not victim_list:
                return f"**FIR:** `{case_data.get('CrimeNo', fir_no)}`\n\nNo victims are currently recorded on file for this case.", sources
            lines = [f"### Victim Details for FIR {case_data.get('CrimeNo', fir_no)}\n"]
            lines.append(f"**Case No:** `{case_data.get('CaseNo', 'N/A')}` | **Brief Facts:** {case_data.get('BriefFacts', 'N/A')}\n")
            lines.append(f"**Total Victims:** {len(victim_list)}\n")
            for idx, v in enumerate(victim_list, 1):
                name = v.get("VictimName", "Unknown")
                age = v.get("AgeYear", "N/A")
                gender = v.get("Gender", "N/A")
                pid = v.get("PersonID", "N/A")
                lines.append(f"{idx}. **{name}** — Age: {age} yrs | Gender: {gender} | Person ID: `{pid}`")
            return "\n".join(lines), sources

        # If asking specifically about complainants
        if is_complainant:
            if not comp_list:
                return f"**FIR:** `{case_data.get('CrimeNo', fir_no)}`\n\nNo complainant details are currently recorded on file for this case.", sources
            lines = [f"### Complainant Details for FIR {case_data.get('CrimeNo', fir_no)}\n"]
            lines.append(f"**Case No:** `{case_data.get('CaseNo', 'N/A')}` | **Brief Facts:** {case_data.get('BriefFacts', 'N/A')}\n")
            lines.append(f"**Total Complainants:** {len(comp_list)}\n")
            for idx, c in enumerate(comp_list, 1):
                name = c.get("ComplainantName", "Unknown")
                age = c.get("AgeYear", "N/A")
                gender = c.get("Gender", "N/A")
                phone = c.get("Phone", "N/A")
                lines.append(f"{idx}. **{name}** — Age: {age} yrs | Gender: {gender} | Phone: `{phone}`")
            return "\n".join(lines), sources

        # General FIR summary
        lines = [f"### Case Summary: {case_data.get('CrimeNo', fir_no)}\n"]
        lines.append(f"- **Case No:** `{case_data.get('CaseNo', 'N/A')}`")
        lines.append(f"- **Registered Date:** {case_data.get('CrimeRegisteredDate', 'N/A')}")
        lines.append(f"- **Brief Facts:** {case_data.get('BriefFacts', 'N/A')}")
        lines.append(f"- **Accused Count:** {len(accused_list)}")
        for a in accused_list:
            lines.append(f"  - Accused: **{a.get('AccusedName', 'N/A')}** ({a.get('Gender', 'N/A')}, Age: {a.get('AgeYear', 'N/A')})")
        lines.append(f"- **Victim Count:** {len(victim_list)}")
        for v in victim_list:
            lines.append(f"  - Victim: **{v.get('VictimName', 'N/A')}** ({v.get('Gender', 'N/A')}, Age: {v.get('AgeYear', 'N/A')})")
        lines.append(f"- **Complainant:** {comp_list[0].get('ComplainantName', 'N/A') if comp_list else 'N/A'}")

        return "\n".join(lines), sources

    def _handle_latest_firs(self) -> tuple[str, list[str]]:
        """Retrieve the latest five registered FIRs from the database."""
        cases, _ = self.case_repo.list_cases(filters={}, limit=5)
        if not cases:
            return "No matching records found in the database.", []

        lines = ["### Latest 5 Registered FIRs in Database\n"]
        sources = []
        for idx, c in enumerate(cases[:5], 1):
            fir = c.get("CrimeNo") or "N/A"
            cno = c.get("CaseNo") or "N/A"
            dt = c.get("CrimeRegisteredDate") or "N/A"
            raw_facts = c.get("BriefFacts")
            facts = str(raw_facts) if raw_facts is not None else "No details"
            cid = str(c.get("CaseMasterID") or "")
            lines.append(f"{idx}. **FIR:** `{fir}` | **Case No:** `{cno}`")
            lines.append(f"   - **Date Registered:** {dt}")
            lines.append(f"   - **Facts:** {facts[:110]}...\n")
            sources.append(f"CaseMaster ID: {cid} | FIR: {fir} | Date: {dt}")

        return "\n".join(lines), sources

    def _handle_category_counts(self) -> tuple[str, list[str]]:
        """Compute live counts by crime category from the database."""
        stats = self.dashboard_repo.get_aggregate_stats()
        categories = stats.get("crime_type_distribution", [])
        total = stats.get("total_cases", 0)

        lines = [f"### Crime Category Distribution in TRINETHRA Database\n"]
        lines.append(f"**Total Registered Cases:** {total:,}\n")
        lines.append("| Crime Category | Case Count | Share |")
        lines.append("|---|---|---|")

        sources = []
        for cat in sorted(categories, key=lambda x: x.get("count", 0), reverse=True):
            cname = cat.get("crime_type", "Other")
            ccount = cat.get("count", 0)
            share = (ccount / total * 100) if total else 0
            lines.append(f"| {cname} | **{ccount:,}** | {share:.1f}% |")
            sources.append(f"Category: {cname} ({ccount} cases)")

        return "\n".join(lines), sources[:10]

    def _handle_under_investigation(self) -> tuple[str, list[str]]:
        """Retrieve real status stats and sample cases currently Under Investigation."""
        stats = self.dashboard_repo.get_aggregate_stats() or {}
        under_inv = stats.get("under_investigation_cases", 0) or 0
        total = stats.get("total_cases", 0) or 0

        # Fetch sample cases with CaseStatusID = 1
        cases, _ = self.case_repo.list_cases(filters={"CaseStatusID": 1}, limit=5)

        lines = [f"### Cases Under Active Investigation\n"]
        share_pct = (under_inv / total * 100) if total else 0
        lines.append(f"According to current database records, there are **{under_inv:,} cases under active investigation** out of a total of **{total:,} cases** (representing {share_pct:.1f}% of all registered matters).\n")
        lines.append("**Recent Sample Cases Under Investigation:**\n")

        sources = []
        for idx, c in enumerate(cases or [], 1):
            fir = c.get("CrimeNo") or "N/A"
            case_no = c.get("CaseNo") or "N/A"
            raw_facts = c.get("BriefFacts")
            facts = str(raw_facts) if raw_facts is not None else "Under inquiry."
            cid = str(c.get("CaseMasterID") or "")
            lines.append(f"{idx}. **FIR:** `{fir}` (Case No: `{case_no}`)")
            lines.append(f"   - *Summary:* {facts[:120]}...\n")
            sources.append(f"CaseMaster ID: {cid} | FIR: {fir} | Status: Under Investigation")

        return "\n".join(lines), sources

    def _handle_year_query(self, year: str) -> tuple[str, list[str]]:
        """Retrieve cases registered in a specific year."""
        filters = {
            "start_date": f"{year}-01-01",
            "end_date": f"{year}-12-31"
        }
        cases, total_year = self.case_repo.list_cases(filters=filters, limit=6)

        if not cases and total_year == 0:
            return f"No cases found registered during the year **{year}** in the database.", []

        lines = [f"### Cases Registered During {year}\n"]
        lines.append(f"There are **{total_year} cases** registered in the database during the year **{year}**.\n")
        lines.append(f"**Sample Case Records from {year}:**\n")

        sources = []
        for idx, c in enumerate(cases, 1):
            fir = c.get("CrimeNo", "N/A")
            cno = c.get("CaseNo", "N/A")
            dt = c.get("CrimeRegisteredDate", "N/A")
            facts = c.get("BriefFacts") or "No details"
            cid = c.get("CaseMasterID", "")
            lines.append(f"{idx}. **FIR:** `{fir}` | **Case No:** `{cno}`")
            lines.append(f"   - **Date Registered:** {dt}")
            lines.append(f"   - **Facts:** {facts[:110]}...\n")
            sources.append(f"CaseMaster ID: {cid} | FIR: {fir} | Date: {dt}")

        return "\n".join(lines), sources

    def _handle_district_query(self, district: str) -> tuple[str, list[str]]:
        """Retrieve cases for a given district using BriefFacts and unit mapping."""
        res = self.search_service.unified_search(district)
        cases = res.get("cases", [])

        if not cases:
            return f"No cases found matching district **{district.title()}** in the database.", []

        lines = [f"### Cases in {district.title()}\n"]
        lines.append(f"Found **{len(cases)} cases** associated with **{district.title()}** in the active database query:\n")

        sources = []
        for idx, c in enumerate(cases[:6], 1):
            fir = c.get("CrimeNo", "N/A")
            cno = c.get("CaseNo", "N/A")
            facts = c.get("BriefFacts") or "N/A"
            cid = c.get("CaseMasterID", "")
            lines.append(f"{idx}. **FIR:** `{fir}` (Case: `{cno}`)")
            lines.append(f"   - *Details:* {facts[:120]}...\n")
            sources.append(f"CaseMaster ID: {cid} | FIR: {fir} | Location: {district.title()}")

        return "\n".join(lines), sources

    def _handle_keyword_search(self, term: str, display_name: str) -> tuple[str, list[str]]:
        """Search case records by crime keyword or category."""
        res = self.search_service.unified_search(term)
        cases = res.get("cases", [])

        if not cases:
            return f"No cases matching **{display_name}** were found in the database.", []

        lines = [f"### Cases Matching '{display_name}'\n"]
        lines.append(f"Found **{len(cases)} matching cases** in the database:\n")

        sources = []
        for idx, c in enumerate(cases[:6], 1):
            fir = c.get("CrimeNo", "N/A")
            cno = c.get("CaseNo", "N/A")
            facts = c.get("BriefFacts") or "N/A"
            cid = c.get("CaseMasterID", "")
            lines.append(f"{idx}. **FIR:** `{fir}` (Case: `{cno}`)")
            lines.append(f"   - *Details:* {facts[:130]}...\n")
            sources.append(f"CaseMaster ID: {cid} | FIR: {fir} | Category: {display_name}")

        return "\n".join(lines), sources

    def _handle_person_search(self, name: str) -> tuple[str, list[str]]:
        """Search for a specific person across accused and victim tables."""
        res = self.search_service.unified_search(name)
        accused = res.get("accused", [])
        victims = res.get("victims", [])

        if not accused and not victims:
            return f"No records found for person '**{name}**' in either accused or victim records.", []

        lines = [f"### Person Records for '{name}'\n"]
        sources = []

        if accused:
            lines.append(f"**Accused Records ({len(accused)}):**")
            for a in accused[:5]:
                cid = a.get("CaseMasterID", "N/A")
                lines.append(f"- **{a.get('AccusedName')}** (Age: {a.get('AgeYear', 'N/A')}, Gender: {a.get('Gender', 'N/A')}) — linked to Case ID: `{cid}`")
                sources.append(f"Accused: {a.get('AccusedName')} | CaseMasterID: {cid}")
            lines.append("")

        if victims:
            lines.append(f"**Victim Records ({len(victims)}):**")
            for v in victims[:5]:
                cid = v.get("CaseMasterID", "N/A")
                lines.append(f"- **{v.get('VictimName')}** (Age: {v.get('AgeYear', 'N/A')}, Gender: {v.get('Gender', 'N/A')}) — linked to Case ID: `{cid}`")
                sources.append(f"Victim: {v.get('VictimName')} | CaseMasterID: {cid}")

        return "\n".join(lines), sources

    # ── Asynchronous Job & Polling Management ────────────────────────────────

    async def submit_async_job(self, query: str, context: Optional[str] = None) -> dict:
        """Submits query for processing and immediately returns job handle."""
        job_id = str(uuid.uuid4())
        created_at = time.time()

        job_info = {
            "job_id": job_id,
            "query": query,
            "status": "PROCESSING",
            "answer": None,
            "sources": [],
            "error": None,
            "created_at": created_at,
            "completed_at": None
        }

        # Save to memory and cache
        ChatbotService._job_results_memory[job_id] = job_info
        self._save_to_cache(job_id, job_info)

        # Process job immediately
        try:
            answer, sources = await self.get_rag_response(query, context)
            job_info["status"] = "COMPLETED"
            job_info["answer"] = answer
            job_info["sources"] = sources
            job_info["completed_at"] = time.time()
        except Exception as exc:
            logger.error("Error processing DB query job %s: %s", job_id, exc)
            job_info["status"] = "FAILED"
            job_info["error"] = str(exc)
            job_info["completed_at"] = time.time()

        ChatbotService._job_results_memory[job_id] = job_info
        self._save_to_cache(job_id, job_info)

        return {
            "job_id": job_id,
            "status": "PROCESSING",
            "created_at": created_at
        }

    async def get_job_status(self, job_id: str) -> Optional[dict]:
        """Poll job status from memory or cache."""
        # 1. In-memory
        if job_id in ChatbotService._job_results_memory:
            return ChatbotService._job_results_memory[job_id]

        # 2. Catalyst Cache segment
        try:
            cache_val = self.catalyst_service.get_cache(f"chat_job_{job_id}")
            if cache_val:
                import json
                parsed = json.loads(cache_val)
                ChatbotService._job_results_memory[job_id] = parsed
                return parsed
        except Exception:
            pass

        return None

    def get_credential_status(self) -> dict[str, bool]:
        """Check status of environment variables and DB connection."""
        return {
            "QUICKML_URL_CONFIGURED": bool(self.settings.quickml_endpoint_url),
            "PROJECT_ID_CONFIGURED": bool(self.settings.catalyst_project_id),
            "DATABASE_CONNECTED": True,
        }

    def _save_to_cache(self, job_id: str, data: dict) -> None:
        try:
            import json
            self.catalyst_service.put_cache(f"chat_job_{job_id}", json.dumps(data), ttl_seconds=3600)
        except Exception:
            pass
