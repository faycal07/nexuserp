from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class VendorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    category: str | None = None
    country: str | None = None
    payment_terms: str = "Net 30"


class VendorOut(ORMModel):
    id: int
    company_id: int
    name: str
    contact_name: str | None
    email: str | None
    phone: str | None
    category: str | None
    country: str | None
    payment_terms: str
    status: str
    created_at: datetime


class PurchaseOrderLineCreate(BaseModel):
    product_id: int | None = None
    description: str = Field(min_length=1, max_length=240)
    quantity: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)


class PurchaseOrderLineOut(ORMModel):
    id: int
    product_id: int | None
    description: str
    quantity: Decimal
    unit_cost: Decimal
    line_total: Decimal


class PurchaseOrderCreate(BaseModel):
    vendor_id: int
    warehouse_id: int | None = None
    order_date: date | None = None
    expected_date: date | None = None
    notes: str | None = None
    lines: list[PurchaseOrderLineCreate] = Field(min_length=1)


class PurchaseOrderOut(ORMModel):
    id: int
    company_id: int
    po_number: str
    vendor_id: int
    vendor_name: str = ""
    warehouse_id: int | None
    status: str
    order_date: date
    expected_date: date | None
    total_amount: Decimal
    notes: str | None
    lines: list[PurchaseOrderLineOut] = []
    created_at: datetime
