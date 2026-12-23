from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AccessContext, record_audit, require_permission
from app.db.session import get_db
from app.models.inventory import Product, StockLevel, StockMove, Warehouse
from app.schemas.inventory import (
    ProductCreate,
    ProductOut,
    ProductUpdate,
    StockLevelOut,
    StockMoveCreate,
    StockMoveOut,
    WarehouseCreate,
    WarehouseOut,
)

router = APIRouter(prefix="/inventory", tags=["Inventory & Warehouses"])


def _serialize_product(p: Product) -> ProductOut:
    total = sum((Decimal(sl.quantity_on_hand) for sl in p.stock_levels), Decimal("0.000"))
    return ProductOut(
        id=p.id,
        company_id=p.company_id,
        sku=p.sku,
        name=p.name,
        category=p.category,
        unit_of_measure=p.unit_of_measure,
        cost_price=p.cost_price,
        sale_price=p.sale_price,
        reorder_point=p.reorder_point,
        product_type=p.product_type,
        description=p.description,
        is_active=p.is_active,
        total_on_hand=total,
        is_low_stock=(p.product_type == "storable" and total <= Decimal(p.reorder_point)),
        created_at=p.created_at,
    )


@router.get("/products", response_model=list[ProductOut])
def list_products(
    q: str | None = Query(default=None),
    ctx: AccessContext = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    stmt = select(Product).where(Product.company_id == ctx.company.id)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(Product.name.ilike(like) | Product.sku.ilike(like))
    products = list(db.scalars(stmt.order_by(Product.created_at.desc())))
    return [_serialize_product(p) for p in products]


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    ctx: AccessContext = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(
        select(Product).where(
            Product.company_id == ctx.company.id, Product.sku == payload.sku.upper()
        )
    ):
        raise HTTPException(status_code=409, detail="Product SKU already exists in this company")

    data = payload.model_dump(exclude={"initial_stock", "warehouse_id"})
    data["sku"] = payload.sku.upper()
    product = Product(company_id=ctx.company.id, **data)
    db.add(product)
    db.flush()

    if payload.initial_stock > 0:
        wh_id = payload.warehouse_id
        if not wh_id:
            wh = db.scalar(
                select(Warehouse)
                .where(Warehouse.company_id == ctx.company.id, Warehouse.is_active.is_(True))
                .order_by(Warehouse.id)
            )
            wh_id = wh.id if wh else None
        if wh_id:
            db.add(
                StockLevel(
                    company_id=ctx.company.id,
                    product_id=product.id,
                    warehouse_id=wh_id,
                    quantity_on_hand=payload.initial_stock,
                )
            )
            db.add(
                StockMove(
                    company_id=ctx.company.id,
                    reference=f"INIT-{product.sku}",
                    product_id=product.id,
                    warehouse_id=wh_id,
                    move_type="in",
                    quantity=payload.initial_stock,
                    notes="Initial opening stock",
                    created_by_id=ctx.user.id,
                )
            )

    record_audit(
        db, ctx, "product.create", "product", product.id, f"Created product {product.sku} - {product.name}"
    )
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    ctx: AccessContext = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
):
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.company_id == ctx.company.id)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    record_audit(db, ctx, "product.update", "product", product.id, f"Updated product {product.sku}")
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    ctx: AccessContext = Depends(require_permission("inventory:delete")),
    db: Session = Depends(get_db),
):
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.company_id == ctx.company.id)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    record_audit(db, ctx, "product.delete", "product", product.id, f"Deleted product {product.sku}")
    db.delete(product)
    db.commit()


# ─── Warehouses ──────────────────────────────────────────────────────────────

@router.get("/warehouses", response_model=list[WarehouseOut])
def list_warehouses(
    ctx: AccessContext = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(Warehouse)
            .where(Warehouse.company_id == ctx.company.id)
            .order_by(Warehouse.id)
        )
    )


@router.post("/warehouses", response_model=WarehouseOut, status_code=status.HTTP_201_CREATED)
def create_warehouse(
    payload: WarehouseCreate,
    ctx: AccessContext = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(
        select(Warehouse).where(
            Warehouse.company_id == ctx.company.id, Warehouse.code == payload.code.upper()
        )
    ):
        raise HTTPException(status_code=409, detail="Warehouse code already exists")
    wh = Warehouse(
        company_id=ctx.company.id,
        code=payload.code.upper(),
        name=payload.name,
        location=payload.location,
    )
    db.add(wh)
    db.flush()
    record_audit(db, ctx, "warehouse.create", "warehouse", wh.id, f"Created warehouse {wh.code}")
    db.commit()
    db.refresh(wh)
    return wh


# ─── Stock Levels & Moves ────────────────────────────────────────────────────

@router.get("/stock-levels", response_model=list[StockLevelOut])
def list_stock_levels(
    ctx: AccessContext = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    levels = list(
        db.scalars(
            select(StockLevel)
            .where(StockLevel.company_id == ctx.company.id)
            .order_by(StockLevel.product_id, StockLevel.warehouse_id)
        )
    )
    return [
        StockLevelOut(
            id=sl.id,
            product_id=sl.product_id,
            product_sku=sl.product.sku,
            product_name=sl.product.name,
            warehouse_id=sl.warehouse_id,
            warehouse_name=sl.warehouse.name,
            quantity_on_hand=sl.quantity_on_hand,
            quantity_reserved=sl.quantity_reserved,
            reorder_point=sl.product.reorder_point,
            is_low_stock=Decimal(sl.quantity_on_hand) <= Decimal(sl.product.reorder_point),
        )
        for sl in levels
    ]


@router.get("/moves", response_model=list[StockMoveOut])
def list_stock_moves(
    limit: int = Query(default=100, ge=1, le=300),
    ctx: AccessContext = Depends(require_permission("inventory:view")),
    db: Session = Depends(get_db),
):
    moves = list(
        db.scalars(
            select(StockMove)
            .where(StockMove.company_id == ctx.company.id)
            .order_by(StockMove.created_at.desc())
            .limit(limit)
        )
    )
    return [
        StockMoveOut(
            id=m.id,
            company_id=m.company_id,
            reference=m.reference,
            product_id=m.product_id,
            product_name=m.product.name if m.product else "",
            product_sku=m.product.sku if m.product else "",
            warehouse_id=m.warehouse_id,
            warehouse_name=m.warehouse.name if m.warehouse else "",
            move_type=m.move_type,
            quantity=m.quantity,
            notes=m.notes,
            created_at=m.created_at,
        )
        for m in moves
    ]


@router.post("/moves", response_model=StockMoveOut, status_code=status.HTTP_201_CREATED)
def create_stock_move(
    payload: StockMoveCreate,
    ctx: AccessContext = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
):
    if payload.move_type not in ("in", "out", "adjustment"):
        raise HTTPException(status_code=400, detail="move_type must be 'in', 'out', or 'adjustment'")

    product = db.scalar(
        select(Product).where(
            Product.id == payload.product_id, Product.company_id == ctx.company.id
        )
    )
    warehouse = db.scalar(
        select(Warehouse).where(
            Warehouse.id == payload.warehouse_id, Warehouse.company_id == ctx.company.id
        )
    )
    if not product or not warehouse:
        raise HTTPException(status_code=404, detail="Product or warehouse not found")

    level = db.scalar(
        select(StockLevel).where(
            StockLevel.product_id == product.id, StockLevel.warehouse_id == warehouse.id
        )
    )
    if not level:
        level = StockLevel(
            company_id=ctx.company.id,
            product_id=product.id,
            warehouse_id=warehouse.id,
            quantity_on_hand=Decimal("0.000"),
        )
        db.add(level)

    if payload.move_type == "in":
        level.quantity_on_hand = Decimal(level.quantity_on_hand) + Decimal(payload.quantity)
    elif payload.move_type == "out":
        level.quantity_on_hand = Decimal(level.quantity_on_hand) - Decimal(payload.quantity)
    else:
        level.quantity_on_hand = Decimal(payload.quantity)

    seq = (
        db.scalar(
            select(func.count(StockMove.id)).where(StockMove.company_id == ctx.company.id)
        )
        or 0
    ) + 1
    reference = payload.reference or f"MV-{date.today().year}-{seq:04d}"

    move = StockMove(
        company_id=ctx.company.id,
        reference=reference,
        product_id=product.id,
        warehouse_id=warehouse.id,
        move_type=payload.move_type,
        quantity=payload.quantity,
        notes=payload.notes,
        created_by_id=ctx.user.id,
    )
    db.add(move)
    db.flush()

    record_audit(
        db,
        ctx,
        "stock_move.create",
        "stock_move",
        move.id,
        f"Stock {move.move_type} {move.quantity} of {product.sku} at {warehouse.code}",
    )
    db.commit()
    db.refresh(move)
    return StockMoveOut(
        id=move.id,
        company_id=move.company_id,
        reference=move.reference,
        product_id=move.product_id,
        product_name=product.name,
        product_sku=product.sku,
        warehouse_id=move.warehouse_id,
        warehouse_name=warehouse.name,
        move_type=move.move_type,
        quantity=move.quantity,
        notes=move.notes,
        created_at=move.created_at,
    )
