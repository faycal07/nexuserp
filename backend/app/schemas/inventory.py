from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=180)
    category: str = "General"
    unit_of_measure: str = "unit"
    cost_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    sale_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    reorder_point: Decimal = Field(default=Decimal("10.000"), ge=0)
    product_type: str = "storable"
    description: str | None = None
    initial_stock: Decimal = Decimal("0.000")
    warehouse_id: int | None = None


class ProductUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    unit_of_measure: str | None = None
    cost_price: Decimal | None = None
    sale_price: Decimal | None = None
    reorder_point: Decimal | None = None
    product_type: str | None = None
    description: str | None = None
    is_active: bool | None = None


class ProductOut(ORMModel):
    id: int
    company_id: int
    sku: str
    name: str
    category: str
    unit_of_measure: str
    cost_price: Decimal
    sale_price: Decimal
    reorder_point: Decimal
    product_type: str
    description: str | None
    is_active: bool
    total_on_hand: Decimal = Decimal("0.000")
    is_low_stock: bool = False
    created_at: datetime


class WarehouseCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=160)
    location: str | None = None


class WarehouseOut(ORMModel):
    id: int
    company_id: int
    code: str
    name: str
    location: str | None
    is_active: bool
    created_at: datetime


class StockMoveCreate(BaseModel):
    product_id: int
    warehouse_id: int
    move_type: str  # in, out, adjustment
    quantity: Decimal = Field(gt=0)
    reference: str | None = None
    notes: str | None = None


class StockMoveOut(ORMModel):
    id: int
    company_id: int
    reference: str
    product_id: int
    product_name: str = ""
    product_sku: str = ""
    warehouse_id: int
    warehouse_name: str = ""
    move_type: str
    quantity: Decimal
    notes: str | None
    created_at: datetime


class StockLevelOut(BaseModel):
    id: int
    product_id: int
    product_sku: str
    product_name: str
    warehouse_id: int
    warehouse_name: str
    quantity_on_hand: Decimal
    quantity_reserved: Decimal
    reorder_point: Decimal
    is_low_stock: bool
