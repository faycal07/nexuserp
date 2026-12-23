from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.auth import serialize_user
from app.core.deps import AccessContext, record_audit, require_permission
from app.core.security import hash_password
from app.db.session import get_db
from app.models.core import AuditLog, Company, Permission, Role, User, UserCompanyRole
from app.schemas.core import (
    AuditLogOut,
    CompanyCreate,
    CompanyOut,
    MembershipAssign,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RoleUpdate,
    UserCreate,
    UserOut,
    UserUpdate,
)

router = APIRouter(prefix="/admin", tags=["Administration & RBAC"])


# ─── Companies ───────────────────────────────────────────────────────────────

@router.get("/companies", response_model=list[CompanyOut])
def list_companies(
    ctx: AccessContext = Depends(require_permission("admin:view")),
    db: Session = Depends(get_db),
):
    return list(db.scalars(select(Company).order_by(Company.id)))


@router.post("/companies", response_model=CompanyOut, status_code=status.HTTP_201_CREATED)
def create_company(
    payload: CompanyCreate,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(Company).where(Company.code == payload.code.upper())):
        raise HTTPException(status_code=409, detail="Company code already exists")

    company = Company(**payload.model_dump())
    company.code = payload.code.upper()
    db.add(company)
    db.flush()

    record_audit(
        db,
        ctx,
        action="company.create",
        entity_type="company",
        entity_id=company.id,
        summary=f"Created subsidiary company {company.name} ({company.code})",
    )
    db.commit()
    db.refresh(company)
    return company


# ─── Permissions & Roles ─────────────────────────────────────────────────────

@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    ctx: AccessContext = Depends(require_permission("admin:view")),
    db: Session = Depends(get_db),
):
    return list(db.scalars(select(Permission).order_by(Permission.module, Permission.code)))


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    ctx: AccessContext = Depends(require_permission("admin:view")),
    db: Session = Depends(get_db),
):
    return list(db.scalars(select(Role).order_by(Role.id)))


@router.post("/roles", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreate,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(Role).where(Role.name == payload.name)):
        raise HTTPException(status_code=409, detail="Role name already exists")

    perms = list(
        db.scalars(select(Permission).where(Permission.code.in_(payload.permission_codes)))
    )
    role = Role(
        name=payload.name,
        description=payload.description,
        is_system=False,
        permissions=perms,
    )
    db.add(role)
    db.flush()

    record_audit(
        db,
        ctx,
        action="role.create",
        entity_type="role",
        entity_id=role.id,
        summary=f"Created role '{role.name}' with {len(perms)} permissions",
    )
    db.commit()
    db.refresh(role)
    return role


@router.patch("/roles/{role_id}", response_model=RoleOut)
def update_role(
    role_id: int,
    payload: RoleUpdate,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    if payload.name is not None and not role.is_system:
        role.name = payload.name
    if payload.description is not None:
        role.description = payload.description
    if payload.permission_codes is not None:
        perms = list(
            db.scalars(select(Permission).where(Permission.code.in_(payload.permission_codes)))
        )
        role.permissions = perms

    record_audit(
        db,
        ctx,
        action="role.update",
        entity_type="role",
        entity_id=role.id,
        summary=f"Updated role '{role.name}' permissions",
    )
    db.commit()
    db.refresh(role)
    return role


# ─── Users & Company Role Assignments ────────────────────────────────────────

@router.get("/users", response_model=list[UserOut])
def list_users(
    ctx: AccessContext = Depends(require_permission("admin:view")),
    db: Session = Depends(get_db),
):
    users = list(db.scalars(select(User).order_by(User.id)))
    return [serialize_user(u) for u in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="Email already registered")

    company_id = payload.company_id or ctx.company.id
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        job_title=payload.job_title,
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_superuser=payload.is_superuser,
        default_company_id=company_id,
    )
    db.add(user)
    db.flush()

    if payload.role_id:
        db.add(
            UserCompanyRole(
                user_id=user.id,
                company_id=company_id,
                role_id=payload.role_id,
            )
        )

    record_audit(
        db,
        ctx,
        action="user.create",
        entity_type="user",
        entity_id=user.id,
        summary=f"Created user account {user.email}",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    record_audit(
        db,
        ctx,
        action="user.update",
        entity_type="user",
        entity_id=user.id,
        summary=f"Updated user account {user.email}",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.post("/users/{user_id}/memberships", response_model=UserOut)
def assign_membership(
    user_id: int,
    payload: MembershipAssign,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    company = db.get(Company, payload.company_id)
    role = db.get(Role, payload.role_id)
    if not company or not role:
        raise HTTPException(status_code=404, detail="Company or Role not found")

    existing = db.scalar(
        select(UserCompanyRole).where(
            UserCompanyRole.user_id == user_id,
            UserCompanyRole.company_id == payload.company_id,
            UserCompanyRole.role_id == payload.role_id,
        )
    )
    if not existing:
        db.add(
            UserCompanyRole(
                user_id=user_id, company_id=payload.company_id, role_id=payload.role_id
            )
        )
        record_audit(
            db,
            ctx,
            action="rbac.assign",
            entity_type="user",
            entity_id=user.id,
            summary=f"Assigned role '{role.name}' in {company.name} to {user.email}",
        )
        db.commit()
        db.refresh(user)

    return serialize_user(user)


@router.delete("/memberships/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_membership(
    membership_id: int,
    ctx: AccessContext = Depends(require_permission("admin:write")),
    db: Session = Depends(get_db),
):
    m = db.get(UserCompanyRole, membership_id)
    if not m:
        raise HTTPException(status_code=404, detail="Membership not found")
    record_audit(
        db,
        ctx,
        action="rbac.revoke",
        entity_type="user_company_role",
        entity_id=membership_id,
        summary=f"Revoked role membership #{membership_id}",
    )
    db.delete(m)
    db.commit()


# ─── Audit Logs ──────────────────────────────────────────────────────────────

@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    ctx: AccessContext = Depends(require_permission("admin:view")),
    db: Session = Depends(get_db),
):
    query = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if not ctx.user.is_superuser:
        query = (
            select(AuditLog)
            .where(AuditLog.company_id == ctx.company.id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
    return list(db.scalars(query))
