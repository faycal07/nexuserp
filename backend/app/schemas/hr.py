from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = None
    budget: Decimal = Decimal("0.00")


class DepartmentOut(ORMModel):
    id: int
    company_id: int
    name: str
    code: str | None
    budget: Decimal
    employee_count: int = 0
    created_at: datetime


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=1, max_length=32)
    full_name: str = Field(min_length=1, max_length=160)
    email: str = Field(min_length=3, max_length=160)
    phone: str | None = None
    job_title: str = Field(min_length=1, max_length=120)
    department_id: int | None = None
    hire_date: date | None = None
    salary: Decimal = Decimal("0.00")


class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    job_title: str | None = None
    department_id: int | None = None
    salary: Decimal | None = None
    status: str | None = None


class EmployeeOut(ORMModel):
    id: int
    company_id: int
    employee_code: str
    full_name: str
    email: str
    phone: str | None
    job_title: str
    department_id: int | None
    department_name: str | None = None
    hire_date: date
    salary: Decimal
    status: str
    created_at: datetime


class LeaveRequestCreate(BaseModel):
    employee_id: int
    leave_type: str = "annual"
    start_date: date
    end_date: date
    reason: str | None = None


class LeaveRequestOut(ORMModel):
    id: int
    company_id: int
    employee_id: int
    employee_name: str = ""
    leave_type: str
    start_date: date
    end_date: date
    days_count: Decimal
    reason: str | None
    status: str
    created_at: datetime
