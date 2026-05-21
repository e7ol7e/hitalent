from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Employee
from app.schemas.employee import EmployeeCreate
from app.services.departments import get_department_or_404


def create_employee(db: Session, department_id: int, payload: EmployeeCreate) -> Employee:
    get_department_or_404(db, department_id)
    employee = Employee(
        department_id=department_id,
        full_name=payload.full_name,
        position=payload.position,
        hired_at=payload.hired_at,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee

