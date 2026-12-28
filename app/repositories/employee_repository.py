"""
Employee repository handling officer data operations.
Maps to Catalyst Employee table.
"""

from __future__ import annotations

from typing import Optional
from app.repositories.master_repository import BaseRepository
from app.utils.sanitizer import sanitize_query_param


class EmployeeRepository(BaseRepository):
    """Encapsulates all ZCQL and Data Store operations for the Employee table."""

    TABLE_NAME = "Employee"

    def _get_next_id(self) -> int:
        """Find max EmployeeID and increment."""
        try:
            q = f"SELECT MAX(Employee.EmployeeID) FROM {self.TABLE_NAME}"
            rows = self.catalyst_service.execute_query(q)
            if rows:
                data = rows[0].get("Employee", rows[0])
                val = list(data.values())[0] if data else None
                if val is not None:
                    return int(val) + 1
        except Exception:
            pass
        return 1001

    def create(self, data: dict) -> dict:
        """Insert a new Employee record."""
        emp_id = data.get("EmployeeID")
        if not emp_id:
            emp_id = self._get_next_id()

        insert_data = {
            "EmployeeID": emp_id,
            "DistrictID": int(data.get("DistrictID")),
            "UnitID": int(data.get("UnitID")),
            "KGID": data.get("KGID"),
            "FirstName": data.get("FirstName"),
        }
        for opt in ("RankID", "DesignationID", "EmployeeDOB", "GenderID", "BloodGroupID", "AppointmentDate"):
            if opt in data and data[opt] is not None:
                insert_data[opt] = data[opt]

        res = self.catalyst_service.insert_row(self.TABLE_NAME, insert_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def get_by_id(self, employee_id: int) -> Optional[dict]:
        """Retrieve an employee record by EmployeeID or ROWID."""
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE Employee.EmployeeID = {int(employee_id)}"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)

        try:
            res = self.catalyst_service.get_row(self.TABLE_NAME, employee_id)
            return self._flatten_single(res, self.TABLE_NAME)
        except Exception:
            return None

    def get_by_kgid(self, kgid: str) -> Optional[dict]:
        """Retrieve an employee record by KGID."""
        cleaned_kgid = sanitize_query_param(kgid)
        query = f"SELECT * FROM {self.TABLE_NAME} WHERE Employee.KGID = '{cleaned_kgid}'"
        raw_rows = self.catalyst_service.execute_query(query)
        if raw_rows:
            return self._flatten_single(raw_rows[0], self.TABLE_NAME)
        return None

    def get_by_email(self, email: str) -> Optional[dict]:
        """Retrieve an employee record by email or KGID or fallback default."""
        cleaned_email = sanitize_query_param(email)
        # Check by KGID if user passed KGID as email
        res = self.get_by_kgid(cleaned_email)
        if res:
            return res
        # If standard officer email, retrieve first employee record
        try:
            query = f"SELECT * FROM {self.TABLE_NAME} LIMIT 1"
            raw_rows = self.catalyst_service.execute_query(query)
            if raw_rows:
                emp = self._flatten_single(raw_rows[0], self.TABLE_NAME)
                emp["email"] = cleaned_email
                emp["name"] = emp.get("FirstName", "Police Officer")
                return emp
        except Exception:
            pass
        return None

    def update(self, employee_id: int, data: dict) -> dict:
        """Update an existing Employee record."""
        existing = self.get_by_id(employee_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Employee with ID {employee_id} not found")

        rowid = existing["ROWID"]
        update_data = {}
        for key in ("DistrictID", "UnitID", "RankID", "DesignationID", "KGID", "FirstName", "EmployeeDOB", "GenderID", "BloodGroupID", "AppointmentDate"):
            if key in data and data[key] is not None:
                update_data[key] = data[key]

        res = self.catalyst_service.update_row(self.TABLE_NAME, rowid, update_data)
        return self._flatten_single(res, self.TABLE_NAME)

    def delete(self, employee_id: int) -> bool:
        """Delete an Employee record."""
        existing = self.get_by_id(employee_id)
        if not existing:
            from app.exceptions.handler import NotFoundException
            raise NotFoundException(f"Employee with ID {employee_id} not found")
        rowid = existing["ROWID"]
        return self.catalyst_service.delete_row(self.TABLE_NAME, rowid)

    def list_all(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """List all employees."""
        query = (
            f"SELECT Employee.ROWID, Employee.EmployeeID, Employee.DistrictID, "
            f"Employee.UnitID, Employee.RankID, Employee.DesignationID, "
            f"Employee.KGID, Employee.FirstName, Employee.EmployeeDOB, "
            f"Employee.GenderID, Employee.BloodGroupID, Employee.AppointmentDate, "
            f"Employee.CREATEDTIME, Employee.MODIFIEDTIME "
            f"FROM {self.TABLE_NAME} LIMIT {limit} OFFSET {offset}"
        )
        raw_rows = self.catalyst_service.execute_query(query)
        return self._flatten_rows(raw_rows, self.TABLE_NAME)
