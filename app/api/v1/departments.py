from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.department import DepartmentCreate, DepartmentDetail, DepartmentRead, DepartmentUpdate
from app.schemas.employee import EmployeeCreate, EmployeeRead
from app.services.departments import create_department, delete_department, get_department_detail, update_department
from app.services.employees import create_employee

router = APIRouter()


@router.post("/departments/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department_endpoint(
    payload: DepartmentCreate,
    db: Annotated[Session, Depends(get_db)],
) -> DepartmentRead:
    return create_department(db, payload)


@router.post("/departments/{department_id}/employees/", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee_endpoint(
    department_id: int,
    payload: EmployeeCreate,
    db: Annotated[Session, Depends(get_db)],
) -> EmployeeRead:
    return create_employee(db, department_id, payload)


@router.get("/departments/{department_id}", response_model=DepartmentDetail)
def get_department_endpoint(
    department_id: int,
    db: Annotated[Session, Depends(get_db)],
    depth: Annotated[int, Query(ge=0, le=5)] = 1,
    include_employees: bool = True,
) -> DepartmentDetail:
    return get_department_detail(db, department_id, depth, include_employees)


@router.patch("/departments/{department_id}", response_model=DepartmentRead)
def update_department_endpoint(
    department_id: int,
    payload: DepartmentUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> DepartmentRead:
    return update_department(db, department_id, payload)


@router.delete("/departments/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department_endpoint(
    department_id: int,
    db: Annotated[Session, Depends(get_db)],
    mode: Annotated[str, Query(pattern="^(cascade|reassign)$")],
    reassign_to_department_id: int | None = None,
) -> Response:
    delete_department(db, department_id, mode, reassign_to_department_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

