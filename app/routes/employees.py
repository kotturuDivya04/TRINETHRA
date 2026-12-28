"""
Employee directory routes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.dependencies import get_catalyst_service, get_current_user
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.common import SuccessResponse
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeResponse

router = APIRouter(prefix="/employees", tags=["Employees (Police Officers)"])


def get_employee_repo(catalyst_service=Depends(get_catalyst_service)) -> EmployeeRepository:
    return EmployeeRepository(catalyst_service)


@router.get("", response_model=SuccessResponse[list[EmployeeResponse]])
async def list_employees(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
    repo: EmployeeRepository = Depends(get_employee_repo)
):
    """Retrieve paginated list of employees / officers."""
    employees = repo.list_all(limit=limit, offset=offset)
    return SuccessResponse(
        message="Employees retrieved successfully",
        data=employees
    )


@router.post("", response_model=SuccessResponse[EmployeeResponse])
async def create_employee(
    payload: EmployeeCreate,
    current_user: dict = Depends(get_current_user),
    repo: EmployeeRepository = Depends(get_employee_repo)
):
    """Register a new police officer / staff employee record."""
    emp = repo.create(payload.model_dump())
    return SuccessResponse(
        message="Employee registered successfully",
        data=emp
    )


@router.get("/{employee_id}", response_model=SuccessResponse[EmployeeResponse])
async def get_employee_details(
    employee_id: int,
    current_user: dict = Depends(get_current_user),
    repo: EmployeeRepository = Depends(get_employee_repo)
):
    """Fetch details of an officer by identifier."""
    emp = repo.get_by_id(employee_id)
    return SuccessResponse(
        message="Employee details retrieved successfully",
        data=emp
    )


@router.put("/{employee_id}", response_model=SuccessResponse[EmployeeResponse])
async def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    current_user: dict = Depends(get_current_user),
    repo: EmployeeRepository = Depends(get_employee_repo)
):
    """Modify details of an existing employee record."""
    emp = repo.update(employee_id, payload.model_dump(exclude_unset=True))
    return SuccessResponse(
        message="Employee updated successfully",
        data=emp
    )


@router.delete("/{employee_id}", response_model=SuccessResponse[dict])
async def delete_employee(
    employee_id: int,
    current_user: dict = Depends(get_current_user),
    repo: EmployeeRepository = Depends(get_employee_repo)
):
    """Delete an employee record from the database."""
    repo.delete(employee_id)
    return SuccessResponse(
        message="Employee deleted successfully",
        data={"employee_id": employee_id}
    )
