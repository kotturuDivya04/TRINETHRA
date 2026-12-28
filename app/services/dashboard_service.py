"""
Dashboard service compiling operational analytics.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from app.repositories.dashboard_repository import DashboardRepository


class DashboardService:
    """Orchestrates analytical aggregations to power the main officer dashboard."""

    def __init__(self, dashboard_repo: DashboardRepository) -> None:
        self.dashboard_repo = dashboard_repo

    def get_dashboard_summary(self) -> dict:
        """Fetch general dashboard counts and aggregate registration trends by month."""
        raw_stats = self.dashboard_repo.get_aggregate_stats()

        # Aggregate registration dates into monthly trends: YYYY-MM
        dates_list = raw_stats.pop("raw_registration_dates", [])
        monthly_counts: Counter = Counter()

        for date_str in dates_list:
            if not date_str:
                continue
            try:
                # Accept formats like YYYY-MM-DD or datetime stamps
                dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
                month_key = dt.strftime("%Y-%m")
                monthly_counts[month_key] += 1
            except Exception:
                # Attempt fallback parsing for plain YYYY-MM-DD
                if len(date_str) >= 7:
                    month_key = date_str[:7]
                    monthly_counts[month_key] += 1

        # Format monthly trends list sorted by date key
        sorted_months = sorted(monthly_counts.keys())
        monthly_trends = [
            {"month": m, "count": monthly_counts[m]} for m in sorted_months
        ]

        raw_stats["monthly_trends"] = monthly_trends
        return raw_stats
