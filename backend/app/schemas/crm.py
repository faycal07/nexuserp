from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    industry: str | None = None
    country: str | None = None
    address: str | None = None
    status: str = "active"
    credit_limit: Decimal = Decimal("0.00")


class CustomerUpdate(BaseModel):
    name: str | None = None
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    industry: str | None = None
    country: str | None = None
    address: str | None = None
    status: str | None = None
    credit_limit: Decimal | None = None


class CustomerOut(ORMModel):
    id: int
    company_id: int
    name: str
    contact_name: str | None
    email: str | None
    phone: str | None
    industry: str | None
    country: str | None
    address: str | None
    status: str
    credit_limit: Decimal
    created_at: datetime


class LeadCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    company_name: str = Field(min_length=1, max_length=160)
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    stage: str = "new"
    expected_value: Decimal = Decimal("0.00")
    probability: int = Field(default=20, ge=0, le=100)
    source: str | None = None
    notes: str | None = None


class LeadUpdate(BaseModel):
    title: str | None = None
    company_name: str | None = None
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    stage: str | None = None
    expected_value: Decimal | None = None
    probability: int | None = Field(default=None, ge=0, le=100)
    source: str | None = None
    notes: str | None = None


class LeadOut(ORMModel):
    id: int
    company_id: int
    title: str
    company_name: str
    contact_name: str | None
    email: str | None
    phone: str | None
    stage: str
    expected_value: Decimal
    probability: int
    source: str | None
    owner_id: int | None
    customer_id: int | None
    notes: str | None
    created_at: datetime


class SalesOrderLineCreate(BaseModel):
    product_id: int | None = None
    description: str = Field(min_length=1, max_length=240)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)


class SalesOrderLineOut(ORMModel):
    id: int
    product_id: int | None
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class SalesOrderCreate(BaseModel):
    customer_id: int
    warehouse_id: int | None = None
    order_date: date | None = None
    notes: str | None = None
    lines: list[SalesOrderLineCreate] = Field(min_length=1)


class SalesOrderOut(ORMModel):
    id: int
    company_id: int
    order_number: str
    customer_id: int
    customer_name: str = ""
    warehouse_id: int | None
    status: str
    order_date: date
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    notes: str | None
    lines: list[SalesOrderLineOut] = []
    created_at: datetime
