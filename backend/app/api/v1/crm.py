from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.accounting import Invoice, InvoiceLine
from app.models.crm import Customer, Lead, SalesOrder, SalesOrderLine
from app.models.inventory import StockLevel, StockMove, Warehouse
from app.schemas.crm import (
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    LeadCreate,
    LeadOut,
    LeadUpdate,
    SalesOrderCreate,
    SalesOrderOut,
)

router = APIRouter(prefix="/crm", tags=["CRM & Sales"])


def _serialize_order(order: SalesOrder) -> SalesOrderOut:
    return SalesOrderOut(
        id=order.id,
        company_id=order.company_id,
        order_number=order.order_number,
        customer_id=order.customer_id,
        customer_name=order.customer.name if order.customer else "",
        warehouse_id=order.warehouse_id,
        status=order.status,
        order_date=order.order_date,
        subtotal=order.subtotal,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        notes=order.notes,
        lines=order.lines,
        created_at=order.created_at,
    )


# ─── Customers ───────────────────────────────────────────────────────────────

@router.get("/customers", response_model=list[CustomerOut])
def list_customers(
    q: str | None = Query(default=None),
    ctx: AccessContext = Depends(require_permission("crm:view")),
    db: Session = Depends(get_db),
):
    stmt = select(Customer).where(Customer.company_id == ctx.company.id)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Customer.name.ilike(like) | Customer.email.ilike(like))
    return list(db.scalars(stmt.order_by(Customer.created_at.desc())))


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    customer = Customer(company_id=ctx.company.id, **payload.model_dump())
    db.add(customer)
    db.flush()
    record_audit(
        db,
        ctx,
        "customer.create",
        "customer",
        customer.id,
        f"Created customer '{customer.name}'",
    )
    db.commit()
    db.refresh(customer)
    return customer


@router.patch("/customers/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.company_id == ctx.company.id)
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)
    record_audit(
        db,
        ctx,
        "customer.update",
        "customer",
        customer.id,
        f"Updated customer '{customer.name}'",
    )
    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    ctx: AccessContext = Depends(require_permission("crm:delete")),
    db: Session = Depends(get_db),
):
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.company_id == ctx.company.id)
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    record_audit(
        db,
        ctx,
        "customer.delete",
        "customer",
        customer.id,
        f"Deleted customer '{customer.name}'",
    )
    db.delete(customer)
    db.commit()


# ─── Leads / Pipeline ────────────────────────────────────────────────────────

@router.get("/leads", response_model=list[LeadOut])
def list_leads(
    stage: str | None = Query(default=None),
    ctx: AccessContext = Depends(require_permission("crm:view")),
    db: Session = Depends(get_db),
):
    stmt = select(Lead).where(Lead.company_id == ctx.company.id)
    if stage:
        stmt = stmt.where(Lead.stage == stage)
    return list(db.scalars(stmt.order_by(Lead.created_at.desc())))


@router.post("/leads", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreate,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    lead = Lead(company_id=ctx.company.id, owner_id=ctx.user.id, **payload.model_dump())
    db.add(lead)
    db.flush()
    record_audit(
        db, ctx, "lead.create", "lead", lead.id, f"Created lead '{lead.title}' ({lead.company_name})"
    )
    db.commit()
    db.refresh(lead)
    return lead


@router.patch("/leads/{lead_id}", response_model=LeadOut)
def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.company_id == ctx.company.id))
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(lead, field, value)
    record_audit(
        db,
        ctx,
        "lead.update",
        "lead",
        lead.id,
        f"Updated lead '{lead.title}' (stage: {lead.stage})",
    )
    db.commit()
    db.refresh(lead)
    return lead


@router.post("/leads/{lead_id}/convert", response_model=CustomerOut)
def convert_lead_to_customer(
    lead_id: int,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.company_id == ctx.company.id))
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    customer = Customer(
        company_id=ctx.company.id,
        name=lead.company_name,
        contact_name=lead.contact_name,
        email=lead.email,
        phone=lead.phone,
        status="active",
    )
    db.add(customer)
    db.flush()

    lead.stage = "won"
    lead.probability = 100
    lead.customer_id = customer.id

    record_audit(
        db,
        ctx,
        "lead.convert",
        "lead",
        lead.id,
        f"Converted lead '{lead.title}' into customer '{customer.name}'",
    )
    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(
    lead_id: int,
    ctx: AccessContext = Depends(require_permission("crm:delete")),
    db: Session = Depends(get_db),
):
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.company_id == ctx.company.id))
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    record_audit(db, ctx, "lead.delete", "lead", lead.id, f"Deleted lead '{lead.title}'")
    db.delete(lead)
    db.commit()


# ─── Sales Orders ────────────────────────────────────────────────────────────

@router.get("/orders", response_model=list[SalesOrderOut])
def list_sales_orders(
    ctx: AccessContext = Depends(require_permission("crm:view")),
    db: Session = Depends(get_db),
):
    orders = list(
        db.scalars(
            select(SalesOrder)
            .where(SalesOrder.company_id == ctx.company.id)
            .order_by(SalesOrder.created_at.desc())
        )
    )
    return [_serialize_order(o) for o in orders]


@router.post("/orders", response_model=SalesOrderOut, status_code=status.HTTP_201_CREATED)
def create_sales_order(
    payload: SalesOrderCreate,
    ctx: AccessContext = Depends(require_permission("crm:write")),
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
        db.scalar(
            select(func.count(SalesOrder.id)).where(SalesOrder.company_id == ctx.company.id)
        )
        or 0
    ) + 1
    order_number = f"SO-{ctx.company.code}-{date.today().year}-{seq:04d}"

    subtotal = Decimal("0.00")
    tax_amount = Decimal("0.00")
    lines: list[SalesOrderLine] = []
    for l in payload.lines:
        base = (l.quantity * l.unit_price).quantize(Decimal("0.01"))
        tax = (base * l.tax_rate / Decimal("100")).quantize(Decimal("0.01"))
        subtotal += base
        tax_amount += tax
        lines.append(
            SalesOrderLine(
                product_id=l.product_id,
                description=l.description,
                quantity=l.quantity,
                unit_price=l.unit_price,
                tax_rate=l.tax_rate,
                line_total=base + tax,
            )
        )

    order = SalesOrder(
        company_id=ctx.company.id,
        order_number=order_number,
        customer_id=customer.id,
        warehouse_id=payload.warehouse_id,
        status="draft",
        order_date=payload.order_date or date.today(),
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_amount=subtotal + tax_amount,
        notes=payload.notes,
        created_by_id=ctx.user.id,
        lines=lines,
    )
    db.add(order)
    db.flush()
    record_audit(
        db,
        ctx,
        "sales_order.create",
        "sales_order",
        order.id,
        f"Created sales order {order.order_number} for {customer.name} ({order.total_amount})",
    )
    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.post("/orders/{order_id}/confirm", response_model=SalesOrderOut)
def confirm_sales_order(
    order_id: int,
    ctx: AccessContext = Depends(require_permission("crm:write")),
    db: Session = Depends(get_db),
):
    order = db.scalar(
        select(SalesOrder).where(
            SalesOrder.id == order_id, SalesOrder.company_id == ctx.company.id
        )
    )
    if not order:
        raise HTTPException(status_code=404, detail="Sales order not found")
    if order.status != "draft":
        raise HTTPException(status_code=400, detail="Only draft orders can be confirmed")

    order.status = "confirmed"

    # Deduct stock if warehouse is specified or default warehouse exists
    wh_id = order.warehouse_id
    if not wh_id:
        wh = db.scalar(
            select(Warehouse)
            .where(Warehouse.company_id == ctx.company.id, Warehouse.is_active.is_(True))
            .order_by(Warehouse.id)
        )
        wh_id = wh.id if wh else None

    if wh_id:
        for line in order.lines:
            if line.product_id:
                level = db.scalar(
                    select(StockLevel).where(
                        StockLevel.product_id == line.product_id,
                        StockLevel.warehouse_id == wh_id,
                    )
                )
                if not level:
                    level = StockLevel(
                        company_id=ctx.company.id,
                        product_id=line.product_id,
                        warehouse_id=wh_id,
                        quantity_on_hand=Decimal("0.000"),
                    )
                    db.add(level)
                level.quantity_on_hand = Decimal(level.quantity_on_hand) - Decimal(line.quantity)
                db.add(
                    StockMove(
                        company_id=ctx.company.id,
                        reference=order.order_number,
                        product_id=line.product_id,
                        warehouse_id=wh_id,
                        move_type="out",
                        quantity=line.quantity,
                        notes=f"Auto-deducted from confirmed {order.order_number}",
                        created_by_id=ctx.user.id,
                    )
                )

    record_audit(
        db,
        ctx,
        "sales_order.confirm",
        "sales_order",
        order.id,
        f"Confirmed sales order {order.order_number}",
    )
    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.post("/orders/{order_id}/invoice")
def create_invoice_from_order(
    order_id: int,
    ctx: AccessContext = Depends(require_permission("accounting:write")),
    db: Session = Depends(get_db),
):
    order = db.scalar(
        select(SalesOrder).where(
            SalesOrder.id == order_id, SalesOrder.company_id == ctx.company.id
        )
    )
    if not order:
        raise HTTPException(status_code=404, detail="Sales order not found")
    if order.status not in ("confirmed",):
        raise HTTPException(status_code=400, detail="Order must be confirmed before invoicing")

    seq = (
        db.scalar(select(func.count(Invoice.id)).where(Invoice.company_id == ctx.company.id)) or 0
    ) + 1
    inv_number = f"INV-{ctx.company.code}-{date.today().year}-{seq:04d}"

    inv = Invoice(
        company_id=ctx.company.id,
        invoice_number=inv_number,
        customer_id=order.customer_id,
        sales_order_id=order.id,
        status="sent",
        issue_date=date.today(),
        due_date=date.today() + timedelta(days=30),
        subtotal=order.subtotal,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        amount_paid=Decimal("0.00"),
        notes=f"Generated from {order.order_number}",
        lines=[
            InvoiceLine(
                description=l.description,
                quantity=l.quantity,
                unit_price=l.unit_price,
                tax_rate=l.tax_rate,
                line_total=l.line_total,
            )
            for l in order.lines
        ],
    )
    db.add(inv)
    order.status = "invoiced"
    db.flush()

    record_audit(
        db,
        ctx,
        "invoice.create_from_order",
        "invoice",
        inv.id,
        f"Generated invoice {inv.invoice_number} from {order.order_number}",
    )
    db.commit()
    return {"invoice_id": inv.id, "invoice_number": inv.invoice_number, "order_status": order.status}
