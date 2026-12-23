from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.accounting import Expense, Invoice, InvoiceLine, Payment
from app.models.crm import Customer
from app.schemas.accounting import (
    ExpenseCreate,
    ExpenseOut,
    InvoiceCreate,
    InvoiceOut,
    PaymentCreate,
)

router = APIRouter(prefix="/accounting", tags=["Invoicing & Accounting"])


def _serialize_invoice(inv: Invoice) -> InvoiceOut:
    due = max(Decimal("0.00"), Decimal(inv.total_amount) - Decimal(inv.amount_paid))
    return InvoiceOut(
        id=inv.id,
        company_id=inv.company_id,
        invoice_number=inv.invoice_number,
        customer_id=inv.customer_id,
        customer_name=inv.customer.name if inv.customer else "",
        sales_order_id=inv.sales_order_id,
        status=inv.status,
        issue_date=inv.issue_date,
        due_date=inv.due_date,
        subtotal=inv.subtotal,
        tax_amount=inv.tax_amount,
        total_amount=inv.total_amount,
        amount_paid=inv.amount_paid,
        balance_due=due,
        notes=inv.notes,
        lines=inv.lines,
        payments=inv.payments,
        created_at=inv.created_at,
    )


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(
    ctx: AccessContext = Depends(require_permission("accounting:view")),
    db: Session = Depends(get_db),
):
    invoices = list(
        db.scalars(
            select(Invoice)
            .where(Invoice.company_id == ctx.company.id)
            .order_by(Invoice.created_at.desc())
        )
    )
    return [_serialize_invoice(i) for i in invoices]


@router.post("/invoices", response_model=InvoiceOut, status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    ctx: AccessContext = Depends(require_permission("accounting:write")),
    db: Session = Depends(get_db),
):
    customer = db.scalar(
        select(Customer).where(
            Customer.id == payload.customer_id, Customer.company_id == ctx.company.id
        )
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    seq = (
        db.scalar(select(func.count(Invoice.id)).where(Invoice.company_id == ctx.company.id)) or 0
    ) + 1
    invoice_number = f"INV-{ctx.company.code}-{date.today().year}-{seq:04d}"

    subtotal = Decimal("0.00")
    tax_amount = Decimal("0.00")
    lines: list[InvoiceLine] = []
    for l in payload.lines:
        base = (l.quantity * l.unit_price).quantize(Decimal("0.01"))
        tax = (base * l.tax_rate / Decimal("100")).quantize(Decimal("0.01"))
        subtotal += base
        tax_amount += tax
        lines.append(
            InvoiceLine(
                description=l.description,
                quantity=l.quantity,
                unit_price=l.unit_price,
                tax_rate=l.tax_rate,
                line_total=base + tax,
            )
        )

    issue = payload.issue_date or date.today()
    due = payload.due_date or (issue + timedelta(days=30))

    inv = Invoice(
        company_id=ctx.company.id,
        invoice_number=invoice_number,
        customer_id=customer.id,
        sales_order_id=payload.sales_order_id,
        status="draft",
        issue_date=issue,
        due_date=due,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_amount=subtotal + tax_amount,
        amount_paid=Decimal("0.00"),
        notes=payload.notes,
        lines=lines,
    )
    db.add(inv)
    db.flush()
    record_audit(
        db,
        ctx,
        "invoice.create",
        "invoice",
        inv.id,
        f"Created invoice {inv.invoice_number} for {customer.name} ({inv.total_amount})",
    )
    db.commit()
    db.refresh(inv)
    return _serialize_invoice(inv)


@router.post("/invoices/{invoice_id}/send", response_model=InvoiceOut)
def send_invoice(
    invoice_id: int,
    ctx: AccessContext = Depends(require_permission("accounting:write")),
    db: Session = Depends(get_db),
):
    inv = db.scalar(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.company_id == ctx.company.id)
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status == "draft":
        inv.status = "sent"
        record_audit(db, ctx, "invoice.send", "invoice", inv.id, f"Sent invoice {inv.invoice_number}")
        db.commit()
        db.refresh(inv)
    return _serialize_invoice(inv)


@router.post("/invoices/{invoice_id}/payments", response_model=InvoiceOut)
def record_payment(
    invoice_id: int,
    payload: PaymentCreate,
    ctx: AccessContext = Depends(require_permission("accounting:write")),
    db: Session = Depends(get_db),
):
    inv = db.scalar(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.company_id == ctx.company.id)
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if inv.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot record payment on a cancelled invoice")

    payment = Payment(
        company_id=ctx.company.id,
        invoice_id=inv.id,
        amount=payload.amount,
        payment_date=payload.payment_date or date.today(),
        method=payload.method,
        reference=payload.reference,
        notes=payload.notes,
    )
    db.add(payment)

    inv.amount_paid = Decimal(inv.amount_paid) + Decimal(payload.amount)
    if inv.amount_paid >= inv.total_amount:
        inv.status = "paid"
    else:
        inv.status = "partial"

    record_audit(
        db,
        ctx,
        "payment.record",
        "invoice",
        inv.id,
        f"Recorded payment of {payload.amount} on {inv.invoice_number}",
    )
    db.commit()
    db.refresh(inv)
    return _serialize_invoice(inv)


# ─── Expenses ────────────────────────────────────────────────────────────────

@router.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(
    ctx: AccessContext = Depends(require_permission("accounting:view")),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Expense)
            .where(Expense.company_id == ctx.company.id)
            .order_by(Expense.created_at.desc())
        )
    )


@router.post("/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    ctx: AccessContext = Depends(require_permission("accounting:write")),
    db: Session = Depends(get_db),
):
    expense = Expense(
        company_id=ctx.company.id,
        title=payload.title,
        category=payload.category,
        amount=payload.amount,
        expense_date=payload.expense_date or date.today(),
        vendor_name=payload.vendor_name,
        notes=payload.notes,
        submitted_by_id=ctx.user.id,
        status="pending",
    )
    db.add(expense)
    db.flush()
    record_audit(
        db,
        ctx,
        "expense.create",
        "expense",
        expense.id,
        f"Submitted expense '{expense.title}' ({expense.amount})",
    )
    db.commit()
    db.refresh(expense)
    return expense


@router.post("/expenses/{expense_id}/{decision}", response_model=ExpenseOut)
def decide_expense(
    expense_id: int,
    decision: str,
    ctx: AccessContext = Depends(require_permission("accounting:approve")),
    db: Session = Depends(get_db),
):
    if decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Decision must be approve or reject")
    expense = db.scalar(
        select(Expense).where(Expense.id == expense_id, Expense.company_id == ctx.company.id)
    )
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    expense.status = "approved" if decision == "approve" else "rejected"
    record_audit(
        db,
        ctx,
        f"expense.{decision}",
        "expense",
        expense.id,
        f"{expense.status.title()} expense '{expense.title}'",
    )
    db.commit()
    db.refresh(expense)
    return expense
