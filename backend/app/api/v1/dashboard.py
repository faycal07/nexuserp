from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, require_permission
from app.db.session import get_db
from app.models.accounting import Expense, Invoice
from app.models.core import AuditLog
from app.models.crm import Customer, Lead, SalesOrder
from app.models.hr import Employee, LeaveRequest
from app.models.inventory import Product, StockLevel
from app.models.projects import Project, Task
from app.models.purchasing import PurchaseOrder

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    ctx: AccessContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    cid = ctx.company.id

    revenue_collected = db.scalar(
        select(func.coalesce(func.sum(Invoice.amount_paid), 0)).where(Invoice.company_id == cid)
    ) or Decimal("0.00")

    invoiced_total = db.scalar(
        select(func.coalesce(func.sum(Invoice.total_amount), 0)).where(
            Invoice.company_id == cid, Invoice.status != "cancelled"
        )
    ) or Decimal("0.00")

    receivables = max(Decimal("0.00"), Decimal(invoiced_total) - Decimal(revenue_collected))

    expenses_approved = db.scalar(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.company_id == cid, Expense.status == "approved"
        )
    ) or Decimal("0.00")

    pipeline_value = db.scalar(
        select(func.coalesce(func.sum(Lead.expected_value), 0)).where(
            Lead.company_id == cid, Lead.stage.notin_(["won", "lost"])
        )
    ) or Decimal("0.00")

    open_leads = db.scalar(
        select(func.count(Lead.id)).where(
            Lead.company_id == cid, Lead.stage.notin_(["won", "lost"])
        )
    ) or 0

    customer_count = db.scalar(
        select(func.count(Customer.id)).where(Customer.company_id == cid)
    ) or 0

    orders_count = db.scalar(
        select(func.count(SalesOrder.id)).where(
            SalesOrder.company_id == cid, SalesOrder.status != "cancelled"
        )
    ) or 0

    purchase_commitments = db.scalar(
        select(func.coalesce(func.sum(PurchaseOrder.total_amount), 0)).where(
            PurchaseOrder.company_id == cid,
            PurchaseOrder.status.in_(["draft", "approved"]),
        )
    ) or Decimal("0.00")

    products = list(db.scalars(select(Product).where(Product.company_id == cid)))
    stock_rows = list(
        db.scalars(
            select(
                StockLevel.product_id,
                func.coalesce(func.sum(StockLevel.quantity_on_hand), 0),
            )
            .where(StockLevel.company_id == cid)
            .group_by(StockLevel.product_id)
        ).all()
    )
    stock_map = dict(
        db.execute(
            select(
                StockLevel.product_id,
                func.coalesce(func.sum(StockLevel.quantity_on_hand), 0),
            )
            .where(StockLevel.company_id == cid)
            .group_by(StockLevel.product_id)
        ).all()
    )
    low_stock_items = [
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "on_hand": float(stock_map.get(p.id, 0)),
            "reorder_point": float(p.reorder_point),
        }
        for p in products
        if p.product_type == "storable"
        and Decimal(stock_map.get(p.id, 0)) <= Decimal(p.reorder_point)
    ]

    employee_count = db.scalar(
        select(func.count(Employee.id)).where(
            Employee.company_id == cid, Employee.status == "active"
        )
    ) or 0

    pending_leaves = db.scalar(
        select(func.count(LeaveRequest.id)).where(
            LeaveRequest.company_id == cid, LeaveRequest.status == "pending"
        )
    ) or 0

    pending_expenses = db.scalar(
        select(func.count(Expense.id)).where(
            Expense.company_id == cid, Expense.status == "pending"
        )
    ) or 0

    active_projects = db.scalar(
        select(func.count(Project.id)).where(
            Project.company_id == cid, Project.status == "active"
        )
    ) or 0

    open_tasks = db.scalar(
        select(func.count(Task.id)).where(Task.company_id == cid, Task.status != "done")
    ) or 0

    # Pipeline stage breakdown
    stage_rows = db.execute(
        select(
            Lead.stage,
            func.count(Lead.id),
            func.coalesce(func.sum(Lead.expected_value), 0),
        )
        .where(Lead.company_id == cid)
        .group_by(Lead.stage)
    ).all()
    stage_map = {stage: (cnt, float(val)) for stage, cnt, val in stage_rows}
    ordered_stages = ["new", "qualified", "proposal", "negotiation", "won", "lost"]
    pipeline_breakdown = [
        {
            "stage": s,
            "count": stage_map.get(s, (0, 0.0))[0],
            "value": stage_map.get(s, (0, 0.0))[1],
        }
        for s in ordered_stages
    ]

    # Task status breakdown
    task_rows = db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.company_id == cid)
        .group_by(Task.status)
    ).all()
    task_map = {status: cnt for status, cnt in task_rows}
    task_breakdown = [
        {"status": s, "count": task_map.get(s, 0)}
        for s in ["todo", "in_progress", "review", "done"]
    ]

    # Recent audit activity
    recent_logs = list(
        db.scalars(
            select(AuditLog)
            .where(AuditLog.company_id == cid)
            .order_by(AuditLog.created_at.desc())
            .limit(8)
        )
    )

    # Recent invoices
    recent_invoices = list(
        db.scalars(
            select(Invoice)
            .where(Invoice.company_id == cid)
            .order_by(Invoice.created_at.desc())
            .limit(5)
        )
    )

    _ = stock_rows

    return {
        "company": {
            "id": ctx.company.id,
            "name": ctx.company.name,
            "currency": ctx.company.currency,
            "code": ctx.company.code,
        },
        "kpis": {
            "revenue_collected": float(revenue_collected),
            "invoiced_total": float(invoiced_total),
            "receivables": float(receivables),
            "expenses_approved": float(expenses_approved),
            "pipeline_value": float(pipeline_value),
            "open_leads": open_leads,
            "customer_count": customer_count,
            "orders_count": orders_count,
            "purchase_commitments": float(purchase_commitments),
            "product_count": len(products),
            "low_stock_count": len(low_stock_items),
            "employee_count": employee_count,
            "pending_leaves": pending_leaves,
            "pending_expenses": pending_expenses,
            "active_projects": active_projects,
            "open_tasks": open_tasks,
        },
        "pipeline_breakdown": pipeline_breakdown,
        "task_breakdown": task_breakdown,
        "low_stock_items": low_stock_items[:6],
        "recent_invoices": [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "customer_name": inv.customer.name if inv.customer else "",
                "status": inv.status,
                "total_amount": float(inv.total_amount),
                "amount_paid": float(inv.amount_paid),
                "due_date": inv.due_date.isoformat(),
            }
            for inv in recent_invoices
        ],
        "recent_activity": [
            {
                "id": log.id,
                "action": log.action,
                "entity_type": log.entity_type,
                "summary": log.summary,
                "user_email": log.user_email,
                "created_at": log.created_at.isoformat(),
            }
            for log in recent_logs
        ],
    }
