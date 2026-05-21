from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Department, Employee
from app.schemas.department import DepartmentCreate, DepartmentDetail, DepartmentRead, DepartmentTree, DepartmentUpdate


def get_department_or_404(db: Session, department_id: int) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return department


def create_department(db: Session, payload: DepartmentCreate) -> Department:
    if payload.parent_id is not None:
        get_department_or_404(db, payload.parent_id)
    ensure_unique_department_name(db, payload.name, payload.parent_id)

    department = Department(name=payload.name, parent_id=payload.parent_id)
    db.add(department)
    commit_or_raise_conflict(db)
    db.refresh(department)
    return department


def update_department(db: Session, department_id: int, payload: DepartmentUpdate) -> Department:
    department = get_department_or_404(db, department_id)
    values = payload.model_dump(exclude_unset=True)

    if "parent_id" in values:
        new_parent_id = values["parent_id"]
        validate_parent_change(db, department_id, new_parent_id)
        department.parent_id = new_parent_id

    if "name" in values:
        department.name = values["name"]

    ensure_unique_department_name(db, department.name, department.parent_id, exclude_id=department.id)

    commit_or_raise_conflict(db)
    db.refresh(department)
    return department


def get_department_detail(
    db: Session,
    department_id: int,
    depth: int,
    include_employees: bool,
) -> DepartmentDetail:
    department = get_department_or_404(db, department_id)
    employees = list_department_employees(db, department_id) if include_employees else []
    children = build_children_tree(db, department_id, depth, include_employees)
    return DepartmentDetail(
        department=DepartmentRead.model_validate(department),
        employees=employees,
        children=children,
    )


def delete_department(
    db: Session,
    department_id: int,
    mode: str,
    reassign_to_department_id: int | None,
) -> None:
    department = get_department_or_404(db, department_id)

    if mode == "cascade":
        db.delete(department)
        db.commit()
        return

    if mode != "reassign":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mode must be cascade or reassign")
    if reassign_to_department_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="reassign_to_department_id is required for reassign mode",
        )
    if reassign_to_department_id == department_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot reassign employees to deleted department",
        )

    target = get_department_or_404(db, reassign_to_department_id)
    descendant_ids = collect_descendant_ids(db, department_id)
    if target.id in descendant_ids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot reassign employees to a department that will be deleted",
        )

    subtree_ids = descendant_ids | {department_id}
    db.query(Employee).filter(Employee.department_id.in_(subtree_ids)).update(
        {Employee.department_id: reassign_to_department_id},
        synchronize_session=False,
    )
    db.delete(department)
    db.commit()


def validate_parent_change(db: Session, department_id: int, parent_id: int | None) -> None:
    if parent_id is None:
        return
    if parent_id == department_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department cannot be its own parent")
    get_department_or_404(db, parent_id)
    if parent_id in collect_descendant_ids(db, department_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department cycle is not allowed")


def ensure_unique_department_name(
    db: Session,
    name: str,
    parent_id: int | None,
    exclude_id: int | None = None,
) -> None:
    query = select(Department.id).where(Department.name == name)
    if parent_id is None:
        query = query.where(Department.parent_id.is_(None))
    else:
        query = query.where(Department.parent_id == parent_id)
    if exclude_id is not None:
        query = query.where(Department.id != exclude_id)

    if db.scalar(query) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department with this name already exists under the same parent",
        )


def collect_descendant_ids(db: Session, department_id: int) -> set[int]:
    descendants: set[int] = set()
    frontier = [department_id]
    while frontier:
        child_ids = list(
            db.scalars(select(Department.id).where(Department.parent_id.in_(frontier)))
        )
        child_ids = [child_id for child_id in child_ids if child_id not in descendants]
        descendants.update(child_ids)
        frontier = child_ids
    return descendants


def build_children_tree(
    db: Session,
    parent_id: int,
    depth: int,
    include_employees: bool,
) -> list[DepartmentTree]:
    if depth <= 0:
        return []

    children = list(
        db.scalars(
            select(Department)
            .where(Department.parent_id == parent_id)
            .order_by(Department.created_at, Department.name)
        )
    )
    result: list[DepartmentTree] = []
    for child in children:
        result.append(
            DepartmentTree(
                id=child.id,
                name=child.name,
                parent_id=child.parent_id,
                created_at=child.created_at,
                employees=list_department_employees(db, child.id) if include_employees else [],
                children=build_children_tree(db, child.id, depth - 1, include_employees),
            )
        )
    return result


def list_department_employees(db: Session, department_id: int) -> list[Employee]:
    return list(
        db.scalars(
            select(Employee)
            .where(Employee.department_id == department_id)
            .order_by(Employee.created_at, Employee.full_name)
        )
    )


def commit_or_raise_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department with this name already exists under the same parent",
        ) from exc
