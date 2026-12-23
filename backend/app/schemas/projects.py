from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class ProjectCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=180)
    description: str | None = None
    status: str = "active"
    budget: Decimal = Decimal("0.00")
    due_date: date | None = None


class ProjectOut(ORMModel):
    id: int
    company_id: int
    code: str
    name: str
    description: str | None
    status: str
    manager_id: int | None
    budget: Decimal
    due_date: date | None
    task_count: int = 0
    done_count: int = 0
    created_at: datetime


class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: str = "todo"
    priority: str = "medium"
    assignee_id: int | None = None
    estimated_hours: Decimal = Decimal("0.00")
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    priority: str | None = None
    assignee_id: int | None = None
    estimated_hours: Decimal | None = None
    due_date: date | None = None


class TaskOut(ORMModel):
    id: int
    company_id: int
    project_id: int
    project_name: str = ""
    title: str
    description: str | None
    status: str
    priority: str
    assignee_id: int | None
    estimated_hours: Decimal
    due_date: date | None
    created_at: datetime


class TimesheetCreate(BaseModel):
    task_id: int
    work_date: date | None = None
    hours: Decimal = Field(gt=0, le=24)
    description: str | None = None


class TimesheetOut(ORMModel):
    id: int
    company_id: int
    task_id: int
    task_title: str = ""
    user_id: int | None
    work_date: date
    hours: Decimal
    description: str | None
    created_at: datetime
