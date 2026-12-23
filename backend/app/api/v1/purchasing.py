from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.inventory import StockLevel, StockMove, Warehouse
from app.models.purchasing import PurchaseOrder, PurchaseOrderLine, Vendor
from app.schemas.purchasing import (
    PurchaseOrderCreate,
    PurchaseOrderOut,
    VendorCreate,
    VendorOut,
)

router = APIRouter(prefix="/purchasing", tags=["Purchasing & Vendors"])


def _serialize_po(po: PurchaseOrder) -> PurchaseOrderOut:
    return PurchaseOrderOut(
        id=po.id,
        company_id=po.company_id,
        po_number=po.po_number,
        vendor_id=po.vendor_id,
        vendor_name=po.vendor.name if po.vendor else "",
        warehouse_id=po.warehouse_id,
        status=po.status,
        order_date=po.order_date,
        expected_date=po.expected_date,
        total_amount=po.total_amount,
        notes=po.notes,
        lines=po.lines,
        created_at=po.created_at,
    )


@router.get("/vendors", response_model=list[VendorOut])
def list_vendors(
    ctx: AccessContext = Depends(require_permission("purchasing:view")),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Vendor)
            .where(Vendor.company_id == ctx.company.id)
            .order_by(Vendor.created_at.desc())
        )
    )


@router.post("/vendors", response_model=VendorOut, status_code=status.HTTP_201_CREATED)
def create_vendor(
    payload: VendorCreate,
    ctx: AccessContext = Depends(require_permission("purchasing:write")),
    db: Session = Depends(get_db),
):
    vendor = Vendor(company_id=ctx.company.id, **payload.model_dump())
    db.add(vendor)
    db.flush()
    record_audit(db, ctx, "vendor.create", "vendor", vendor.id, f"Created vendor '{vendor.name}'")
    db.commit()
    db.refresh(vendor)
    return vendor


@router.get("/orders", response_model=list[PurchaseOrderOut])
def list_purchase_orders(
    ctx: AccessContext = Depends(require_permission("purchasing:view")),
    db: Session = Depends(get_db),
):
    orders = list(
        db.scalars(
            select(PurchaseOrder)
            .where(PurchaseOrder.company_id == ctx.company.id)
            .order_by(PurchaseOrder.created_at.desc())
        )
    )
    return [_serialize_po(po) for po in orders]


@router.post("/orders", response_model=PurchaseOrderOut, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    ctx: AccessContext = Depends(require_permission("purchasing:write")),
    db: Session = Depends(get_db),
):
    vendor = db.scalar(
        select(Vendor).where(Vendor.id == payload.vendor_id, Vendor.company_id == ctx.company.id)
    )
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    seq = (
        db.scalar(
            select(func.count(PurchaseOrder.id)).where(PurchaseOrder.company_id == ctx.company.id)
        )
        or 0
    ) + 1
    po_number = f"PO-{ctx.company.code}-{date.today().year}-{seq:04d}"

    total = Decimal("0.00")
    lines: list[PurchaseOrderLine] = []
    for l in payload.lines:
        lt = (l.quantity * l.unit_cost).quantize(Decimal("0.01"))
        total += lt
        lines.append(
            PurchaseOrderLine(
                product_id=l.product_id,
                description=l.description,
                quantity=l.quantity,
                unit_cost=l.unit_cost,
                line_total=lt,
            )
        )

    po = PurchaseOrder(
        company_id=ctx.company.id,
        po_number=po_number,
        vendor_id=vendor.id,
        warehouse_id=payload.warehouse_id,
        status="draft",
        order_date=payload.order_date or date.today(),
        expected_date=payload.expected_date,
        total_amount=total,
        notes=payload.notes,
        created_by_id=ctx.user.id,
        lines=lines,
    )
    db.add(po)
    db.flush()
    record_audit(
        db,
        ctx,
        "purchase_order.create",
        "purchase_order",
        po.id,
        f"Created purchase order {po.po_number} for {vendor.name} ({po.total_amount})",
    )
    db.commit()
    db.refresh(po)
    return _serialize_po(po)


@router.post("/orders/{order_id}/approve", response_model=PurchaseOrderOut)
def approve_purchase_order(
    order_id: int,
    ctx: AccessContext = Depends(require_permission("purchasing:approve")),
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.id == order_id, PurchaseOrder.company_id == ctx.company.id
        )
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.status != "draft":
        raise HTTPException(status_code=400, detail="Only draft purchase orders can be approved")
    po.status = "approved"
    record_audit(
        db, ctx, "purchase_order.approve", "purchase_order", po.id, f"Approved {po.po_number}"
    )
    db.commit()
    db.refresh(po)
    return _serialize_po(po)


@router.post("/orders/{order_id}/receive", response_model=PurchaseOrderOut)
def receive_purchase_order(
    order_id: int,
    ctx: AccessContext = Depends(require_permission("purchasing:approve")),
    db: Session = Depends(get_db),
):
    po = db.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.id == order_id, PurchaseOrder.company_id == ctx.company.id
        )
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    if po.status != "approved":
        raise HTTPException(status_code=400, detail="Only approved purchase orders can be received")

    po.status = "received"

    wh_id = po.warehouse_id
    if not wh_id:
        wh = db.scalar(
            select(Warehouse)
            .where(Warehouse.company_id == ctx.company.id, Warehouse.is_active.is_(True))
            .order_by(Warehouse.id)
        )
        wh_id = wh.id if wh else None

    if wh_id:
        for line in po.lines:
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
                level.quantity_on_hand = Decimal(level.quantity_on_hand) + Decimal(line.quantity)
                db.add(
                    StockMove(
                        company_id=ctx.company.id,
                        reference=po.po_number,
                        product_id=line.product_id,
                        warehouse_id=wh_id,
                        move_type="in",
                        quantity=line.quantity,
                        notes=f"Auto-received from {po.po_number}",
                        created_by_id=ctx.user.id,
                    )
                )

    record_audit(
        db,
        ctx,
        "purchase_order.receive",
        "purchase_order",
        po.id,
        f"Received {po.po_number} into warehouse stock",
    )
    db.commit()
    db.refresh(po)
    return _serialize_po(po)
