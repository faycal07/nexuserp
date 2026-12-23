from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.hr import Department, Employee, LeaveRequest
from app.schemas.hr import (
    DepartmentCreate,
    DepartmentOut,
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    LeaveRequestCreate,
    LeaveRequestOut,
)

router = APIRouter(prefix="/hr", tags=["HR & Employees"])


def _serialize_employee(emp: Employee) -> EmployeeOut:
    return EmployeeOut(
        id=emp.id,
        company_id=emp.company_id,
        employee_code=emp.employee_code,
        full_name=emp.full_name,
        email=emp.email,
        phone=emp.phone,
        job_title=emp.job_title,
        department_id=emp.department_id,
        department_name=emp.department.name if emp.department else None,
        hire_date=emp.hire_date,
        salary=emp.salary,
        status=emp.status,
        created_at=emp.created_at,
    )


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    ctx: AccessContext = Depends(require_permission("hr:view")),
    db: Session = Depends(get_db),
):
    depts = list(
        db.scalars(
            select(Department)
            .where(Department.company_id == ctx.company.id)
            .order_by(Department.name)
        )
    )
    counts = dict(
        db.execute(
            select(Employee.department_id, func.count(Employee.id))
            .where(Employee.company_id == ctx.company.id)
            .group_by(Employee.department_id)
        ).all()
    )
    return [
        DepartmentOut(
            id=d.id,
            company_id=d.company_id,
            name=d.name,
            code=d.code,
            budget=d.budget,
            employee_count=counts.get(d.id, 0),
            created_at=d.created_at,
        )
        for d in depts
    ]


@router.post("/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    ctx: AccessContext = Depends(require_permission("hr:write")),
    db: Session = Depends(get_db),
):
    dept = Department(company_id=ctx.company.id, **payload.model_dump())
    db.add(dept)
    db.flush()
    record_audit(
        db, ctx, "department.create", "department", dept.id, f"Created department '{dept.name}'"
    )
    db.commit()
    db.refresh(dept)
    return DepartmentOut(
        id=dept.id,
        company_id=dept.company_id,
        name=dept.name,
        code=dept.code,
        budget=dept.budget,
        employee_count=0,
        created_at=dept.created_at,
    )


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(
    ctx: AccessContext = Depends(require_permission("hr:view")),
    db: Session = Depends(get_db),
):
    emps = list(
        db.scalars(
            select(Employee)
            .where(Employee.company_id == ctx.company.id)
            .order_by(Employee.full_name)
        )
    )
    return [_serialize_employee(e) for e in emps]


@router.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    ctx: AccessContext = Depends(require_permission("hr:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(
        select(Employee).where(
            Employee.company_id == ctx.company.id,
            Employee.employee_code == payload.employee_code.upper(),
        )
    ):
        raise HTTPException(status_code=409, detail="Employee code already exists")

    emp = Employee(
        company_id=ctx.company.id,
        employee_code=payload.employee_code.upper(),
        full_name=payload.full_name,
        email=payload.email.lower(),
        phone=payload.phone,
        job_title=payload.job_title,
        department_id=payload.department_id,
        hire_date=payload.hire_date or date.today(),
        salary=payload.salary,
    )
    db.add(emp)
    db.flush()
    record_audit(
        db,
        ctx,
        "employee.create",
        "employee",
        emp.id,
        f"Added employee {emp.full_name} ({emp.employee_code})",
    )
    db.commit()
    db.refresh(emp)
    return _serialize_employee(emp)


@router.patch("/employees/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    ctx: AccessContext = Depends(require_permission("hr:write")),
    db: Session = Depends(get_db),
):
    emp = db.scalar(
        select(Employee).where(Employee.id == employee_id, Employee.company_id == ctx.company.id)
    )
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(emp, field, value)
    record_audit(db, ctx, "employee.update", "employee", emp.id, f"Updated employee {emp.full_name}")
    db.commit()
    db.refresh(emp)
    return _serialize_employee(emp)


@router.get("/leave-requests", response_model=list[LeaveRequestOut])
def list_leave_requests(
    ctx: AccessContext = Depends(require_permission("hr:view")),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(LeaveRequest)
            .where(LeaveRequest.company_id == ctx.company.id)
            .order_by(LeaveRequest.created_at.desc())
        )
    )
    return [
        LeaveRequestOut(
            id=r.id,
            company_id=r.company_id,
            employee_id=r.employee_id,
            employee_name=r.employee.full_name if r.employee else "",
            leave_type=r.leave_type,
            start_date=r.start_date,
            end_date=r.end_date,
            days_count=r.days_count,
            reason=r.reason,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/leave-requests", response_model=LeaveRequestOut, status_code=status.HTTP_201_CREATED)
def create_leave_request(
    payload: LeaveRequestCreate,
    ctx: AccessContext = Depends(require_permission("hr:write")),
    db: Session = Depends(get_db),
):
    emp = db.scalar(
        select(Employee).where(
            Employee.id == payload.employee_id, Employee.company_id == ctx.company.id
        )
    )
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date cannot precede start date")

    days = Decimal((payload.end_date - payload.start_date).days + 1)
    lr = LeaveRequest(
        company_id=ctx.company.id,
        employee_id=emp.id,
        leave_type=payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        days_count=days,
        reason=payload.reason,
        status="pending",
    )
    db.add(lr)
    db.flush()
    record_audit(
        db,
        ctx,
        "leave.create",
        "leave_request",
        lr.id,
        f"Leave request ({lr.leave_type}, {days}d) for {emp.full_name}",
    )
    db.commit()
    db.refresh(lr)
    return LeaveRequestOut(
        id=lr.id,
        company_id=lr.company_id,
        employee_id=lr.employee_id,
        employee_name=emp.full_name,
        leave_type=lr.leave_type,
        start_date=lr.start_date,
        end_date=lr.end_date,
        days_count=lr.days_count,
        reason=lr.reason,
        status=lr.status,
        created_at=lr.created_at,
    )


@router.post("/leave-requests/{request_id}/{decision}", response_model=LeaveRequestOut)
def decide_leave_request(
    request_id: int,
    decision: str,
    ctx: AccessContext = Depends(require_permission("hr:approve")),
    db: Session = Depends(get_db),
):
    if decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Decision must be approve or reject")
    lr = db.scalar(
        select(LeaveRequest).where(
            LeaveRequest.id == request_id, LeaveRequest.company_id == ctx.company.id
        )
    )
    if not lr:
        raise HTTPException(status_code=404, detail="Leave request not found")

    lr.status = "approved" if decision == "approve" else "rejected"
    lr.approved_by_id = ctx.user.id
    record_audit(
        db,
        ctx,
        f"leave.{decision}",
        "leave_request",
        lr.id,
        f"{lr.status.title()} leave request for {lr.employee.full_name}",
    )
    db.commit()
    db.refresh(lr)
    return LeaveRequestOut(
        id=lr.id,
        company_id=lr.company_id,
        employee_id=lr.employee_id,
        employee_name=lr.employee.full_name if lr.employee else "",
        leave_type=lr.leave_type,
        start_date=lr.start_date,
        end_date=lr.end_date,
        days_count=lr.days_count,
        reason=lr.reason,
        status=lr.status,
        created_at=lr.created_at,
    )
