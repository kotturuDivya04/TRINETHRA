"""
Report repository tracking generated document exports.
Maps to Catalyst Report table (if provisioned) with graceful fallback.
"""

from __future__ import annotations

from typing import Optional
from app.logging.config import get_logger
from app.repositories.master_repository import BaseRepository

logger = get_logger(__name__)


class ReportRepository(BaseRepository):
    """Encapsulates ZCQL and Data Store operations for tracking report metadata."""

    TABLE_NAME = "Report"

    def create(self, data: dict) -> dict:
        """Insert a metadata record of a newly generated report document."""
        insert_data = {
            "report_type": data.get("report_type"),
            "file_name": data.get("file_name"),
            "file_url": data.get("file_url"),
            "catalyst_file_id": str(data.get("catalyst_file_id")),
            "officer_email": data.get("officer_email"),
        }
        try:
            res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception as exc:
            logger.warning("Report metadata insert in Data Store failed (table may not exist): %s", exc)
            return {
                "ROWID": data.get("catalyst_file_id"),
                "generated_at": data.get("generated_at"),
                **insert_data,
            }

    def get_by_id(self, report_id: int) -> Optional[dict]:
        """Retrieve report metadata by ROWID."""
        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, report_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def list_reports(self, limit: int = 50) -> list[dict]:
        """Fetch list of previously generated reports in descending order."""
        try:
            query = (
                f"SELECT Report.ROWID, Report.report_type, Report.file_name, "
                f"Report.file_url, Report.catalyst_file_id, Report.officer_email, "
                f"Report.CREATEDTIME "
                f"FROM {self.TABLE_NAME} "
                f"LIMIT {limit}"
            )
            raw_rows = self.catalyst_service.execute_query(query)
            reports = self._flatten_rows(raw_rows, self.TABLE_NAME)
            for r in reports:
                if "CREATEDTIME" in r:
                    r["generated_at"] = r.pop("CREATEDTIME")
            return reports
        except Exception as exc:
            logger.warning("Failed to query Report table: %s", exc)
            return []
