from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    company_id: int | None = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    active_company_id: int


class RefreshRequest(BaseModel):
    refresh_token: str


class CompanyOut(ORMModel):
    id: int
    name: str
    code: str
    currency: str
    country: str
    tax_id: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    is_active: bool
    created_at: datetime


class CompanyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=32)
    currency: str = "USD"
    country: str = "United States"
    tax_id: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None


class PermissionOut(ORMModel):
    id: int
    code: str
    module: str
    description: str


class RoleOut(ORMModel):
    id: int
    name: str
    description: str
    is_system: bool
    permissions: list[PermissionOut] = []


class RoleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = ""
    permission_codes: list[str] = []


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    permission_codes: list[str] | None = None


class MembershipOut(BaseModel):
    id: int
    company_id: int
    company_name: str
    company_code: str
    role_id: int
    role_name: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    job_title: str | None = None
    is_active: bool
    is_superuser: bool
    default_company_id: int | None = None
    last_login_at: datetime | None = None
    memberships: list[MembershipOut] = []


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    job_title: str | None = None
    password: str = Field(min_length=8, max_length=128)
    is_superuser: bool = False
    company_id: int | None = None
    role_id: int | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    job_title: str | None = None
    is_active: bool | None = None
    is_superuser: bool | None = None


class MembershipAssign(BaseModel):
    company_id: int
    role_id: int


class MeResponse(BaseModel):
    user: UserOut
    active_company: CompanyOut
    accessible_companies: list[CompanyOut]
    roles: list[str]
    permissions: list[str]


class AuditLogOut(ORMModel):
    id: int
    company_id: int | None
    user_id: int | None
    user_email: str | None
    action: str
    entity_type: str
    entity_id: str | None
    summary: str
    details: dict[str, Any] | None = None
    created_at: datetime
