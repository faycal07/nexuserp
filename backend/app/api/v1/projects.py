from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.projects import Project, Task, Timesheet
from app.schemas.projects import (
    ProjectCreate,
    ProjectOut,
    TaskCreate,
    TaskOut,
    TaskUpdate,
    TimesheetCreate,
    TimesheetOut,
)

router = APIRouter(prefix="/projects", tags=["Projects & Tasks"])


@router.get("", response_model=list[ProjectOut])
def list_projects(
    ctx: AccessContext = Depends(require_permission("projects:view")),
    db: Session = Depends(get_db),
):
    projects = list(
        db.scalars(
            select(Project)
            .where(Project.company_id == ctx.company.id)
            .order_by(Project.created_at.desc())
        )
    )
    total_counts = dict(
        db.execute(
            select(Task.project_id, func.count(Task.id))
            .where(Task.company_id == ctx.company.id)
            .group_by(Task.project_id)
        ).all()
    )
    done_counts = dict(
        db.execute(
            select(Task.project_id, func.count(Task.id))
            .where(Task.company_id == ctx.company.id, Task.status == "done")
            .group_by(Task.project_id)
        ).all()
    )
    return [
        ProjectOut(
            id=p.id,
            company_id=p.company_id,
            code=p.code,
            name=p.name,
            description=p.description,
            status=p.status,
            manager_id=p.manager_id,
            budget=p.budget,
            due_date=p.due_date,
            task_count=total_counts.get(p.id, 0),
            done_count=done_counts.get(p.id, 0),
            created_at=p.created_at,
        )
        for p in projects
    ]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    ctx: AccessContext = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(
        select(Project).where(
            Project.company_id == ctx.company.id, Project.code == payload.code.upper()
        )
    ):
        raise HTTPException(status_code=409, detail="Project code already exists")
    p = Project(
        company_id=ctx.company.id,
        code=payload.code.upper(),
        name=payload.name,
        description=payload.description,
        status=payload.status,
        manager_id=ctx.user.id,
        budget=payload.budget,
        due_date=payload.due_date,
    )
    db.add(p)
    db.flush()
    record_audit(db, ctx, "project.create", "project", p.id, f"Created project {p.code} - {p.name}")
    db.commit()
    db.refresh(p)
    return ProjectOut(
        id=p.id,
        company_id=p.company_id,
        code=p.code,
        name=p.name,
        description=p.description,
        status=p.status,
        manager_id=p.manager_id,
        budget=p.budget,
        due_date=p.due_date,
        task_count=0,
        done_count=0,
        created_at=p.created_at,
    )


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    project_id: int | None = Query(default=None),
    ctx: AccessContext = Depends(require_permission("projects:view")),
    db: Session = Depends(get_db),
):
    stmt = select(Task).where(Task.company_id == ctx.company.id)
    if project_id:
        stmt = stmt.where(Task.project_id == project_id)
    tasks = list(db.scalars(stmt.order_by(Task.created_at.desc())))
    proj_map = dict(
        db.execute(
            select(Project.id, Project.name).where(Project.company_id == ctx.company.id)
        ).all()
    )
    return [
        TaskOut(
            id=t.id,
            company_id=t.company_id,
            project_id=t.project_id,
            project_name=proj_map.get(t.project_id, ""),
            title=t.title,
            description=t.description,
            status=t.status,
            priority=t.priority,
            assignee_id=t.assignee_id,
            estimated_hours=t.estimated_hours,
            due_date=t.due_date,
            created_at=t.created_at,
        )
        for t in tasks
    ]


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    ctx: AccessContext = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    project = db.scalar(
        select(Project).where(
            Project.id == payload.project_id, Project.company_id == ctx.company.id
        )
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    task = Task(company_id=ctx.company.id, **payload.model_dump())
    db.add(task)
    db.flush()
    record_audit(db, ctx, "task.create", "task", task.id, f"Created task '{task.title}'")
    db.commit()
    db.refresh(task)
    return TaskOut(
        id=task.id,
        company_id=task.company_id,
        project_id=task.project_id,
        project_name=project.name,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        estimated_hours=task.estimated_hours,
        due_date=task.due_date,
        created_at=task.created_at,
    )


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    ctx: AccessContext = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    task = db.scalar(select(Task).where(Task.id == task_id, Task.company_id == ctx.company.id))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    record_audit(
        db, ctx, "task.update", "task", task.id, f"Updated task '{task.title}' (status: {task.status})"
    )
    db.commit()
    db.refresh(task)
    project = db.get(Project, task.project_id)
    return TaskOut(
        id=task.id,
        company_id=task.company_id,
        project_id=task.project_id,
        project_name=project.name if project else "",
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        estimated_hours=task.estimated_hours,
        due_date=task.due_date,
        created_at=task.created_at,
    )


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    ctx: AccessContext = Depends(require_permission("projects:delete")),
    db: Session = Depends(get_db),
):
    task = db.scalar(select(Task).where(Task.id == task_id, Task.company_id == ctx.company.id))
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    record_audit(db, ctx, "task.delete", "task", task.id, f"Deleted task '{task.title}'")
    db.delete(task)
    db.commit()


@router.get("/timesheets", response_model=list[TimesheetOut])
def list_timesheets(
    ctx: AccessContext = Depends(require_permission("projects:view")),
    db: Session = Depends(get_db),
):
    rows = list(
        db.scalars(
            select(Timesheet)
            .where(Timesheet.company_id == ctx.company.id)
            .order_by(Timesheet.work_date.desc(), Timesheet.id.desc())
        )
    )
    return [
        TimesheetOut(
            id=ts.id,
            company_id=ts.company_id,
            task_id=ts.task_id,
            task_title=ts.task.title if ts.task else "",
            user_id=ts.user_id,
            work_date=ts.work_date,
            hours=ts.hours,
            description=ts.description,
            created_at=ts.created_at,
        )
        for ts in rows
    ]


@router.post("/timesheets", response_model=TimesheetOut, status_code=status.HTTP_201_CREATED)
def log_timesheet(
    payload: TimesheetCreate,
    ctx: AccessContext = Depends(require_permission("projects:write")),
    db: Session = Depends(get_db),
):
    task = db.scalar(
        select(Task).where(Task.id == payload.task_id, Task.company_id == ctx.company.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    ts = Timesheet(
        company_id=ctx.company.id,
        task_id=task.id,
        user_id=ctx.user.id,
        work_date=payload.work_date or date.today(),
        hours=payload.hours,
        description=payload.description,
    )
    db.add(ts)
    db.flush()
    record_audit(
        db, ctx, "timesheet.log", "timesheet", ts.id, f"Logged {ts.hours}h on '{task.title}'"
    )
    db.commit()
    db.refresh(ts)
    return TimesheetOut(
        id=ts.id,
        company_id=ts.company_id,
        task_id=ts.task_id,
        task_title=task.title,
        user_id=ts.user_id,
        work_date=ts.work_date,
        hours=ts.hours,
        description=ts.description,
        created_at=ts.created_at,
    )
