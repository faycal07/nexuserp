from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.core import ORMModel


class InvoiceLineCreate(BaseModel):
    description: str = Field(min_length=1, max_length=240)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)


class InvoiceLineOut(ORMModel):
    id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    payment_date: date | None = None
    method: str = "bank_transfer"
    reference: str | None = None
    notes: str | None = None


class PaymentOut(ORMModel):
    id: int
    invoice_id: int
    amount: Decimal
    payment_date: date
    method: str
    reference: str | None
    notes: str | None
    created_at: datetime


class InvoiceCreate(BaseModel):
    customer_id: int
    sales_order_id: int | None = None
    issue_date: date | None = None
    due_date: date | None = None
    notes: str | None = None
    lines: list[InvoiceLineCreate] = Field(min_length=1)


class InvoiceOut(ORMModel):
    id: int
    company_id: int
    invoice_number: str
    customer_id: int
    customer_name: str = ""
    sales_order_id: int | None
    status: str
    issue_date: date
    due_date: date
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal = Decimal("0.00")
    notes: str | None
    lines: list[InvoiceLineOut] = []
    payments: list[PaymentOut] = []
    created_at: datetime


class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    category: str = "Operations"
    amount: Decimal = Field(gt=0)
    expense_date: date | None = None
    vendor_name: str | None = None
    notes: str | None = None


class ExpenseOut(ORMModel):
    id: int
    company_id: int
    title: str
    category: str
    amount: Decimal
    expense_date: date
    status: str
    submitted_by_id: int | None
    vendor_name: str | None
    notes: str | None
    created_at: datetime
