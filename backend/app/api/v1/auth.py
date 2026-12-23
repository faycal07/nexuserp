from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import (
    AccessContext,
    get_access_context,
    get_accessible_companies,
    record_audit,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.core import Company, Role, User, UserCompanyRole
from app.schemas.core import (
    CompanyOut,
    LoginRequest,
    MeResponse,
    MembershipOut,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(user: User) -> UserOut:
    memberships = [
        MembershipOut(
            id=m.id,
            company_id=m.company_id,
            company_name=m.company.name if m.company else "",
            company_code=m.company.code if m.company else "",
            role_id=m.role_id,
            role_name=m.role.name if m.role else "",
        )
        for m in user.memberships
    ]
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        job_title=user.job_title,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        default_company_id=user.default_company_id,
        last_login_at=user.last_login_at,
        memberships=memberships,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact your administrator.",
        )

    companies = get_accessible_companies(db, user)
    if not companies:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active company is assigned to this user",
        )

    active_company = next(
        (c for c in companies if c.id == user.default_company_id), companies[0]
    )
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.id, {"company_id": active_company.id}),
        refresh_token=create_refresh_token(user.id),
        active_company_id=active_company.id,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    company = (
        db.get(Company, payload.company_id)
        if payload.company_id
        else db.scalar(select(Company).where(Company.is_active.is_(True)).order_by(Company.id))
    )
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active company available for registration",
        )

    employee_role = db.scalar(select(Role).where(Role.name == "Employee"))
    if not employee_role:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Default Employee role not configured",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        job_title="Team Member",
        hashed_password=hash_password(payload.password),
        is_active=True,
        is_superuser=False,
        default_company_id=company.id,
    )
    db.add(user)
    db.flush()

    db.add(UserCompanyRole(user_id=user.id, company_id=company.id, role_id=employee_role.id))
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(user.id, {"company_id": company.id}),
        refresh_token=create_refresh_token(user.id),
        active_company_id=company.id,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    if claims.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = db.get(User, int(claims["sub"]))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    companies = get_accessible_companies(db, user)
    if not companies:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active company assigned",
        )
    active_company = next(
        (c for c in companies if c.id == user.default_company_id), companies[0]
    )
    return TokenResponse(
        access_token=create_access_token(user.id, {"company_id": active_company.id}),
        refresh_token=create_refresh_token(user.id),
        active_company_id=active_company.id,
    )


@router.get("/me", response_model=MeResponse)
def get_me(
    ctx: AccessContext = Depends(get_access_context),
    db: Session = Depends(get_db),
):
    companies = get_accessible_companies(db, ctx.user)
    return MeResponse(
        user=serialize_user(ctx.user),
        active_company=CompanyOut.model_validate(ctx.company),
        accessible_companies=[CompanyOut.model_validate(c) for c in companies],
        roles=ctx.roles,
        permissions=sorted(ctx.permissions),
    )


@router.post("/switch-company/{company_id}", response_model=MeResponse)
def switch_company(
    company_id: int,
    ctx: AccessContext = Depends(get_access_context),
    db: Session = Depends(get_db),
):
    companies = get_accessible_companies(db, ctx.user)
    target = next((c for c in companies if c.id == company_id), None)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this company",
        )

    ctx.user.default_company_id = target.id
    record_audit(
        db,
        ctx,
        action="company.switch",
        entity_type="company",
        entity_id=target.id,
        summary=f"Switched active company to {target.name}",
    )
    db.commit()
    db.refresh(ctx.user)

    new_ctx = get_access_context(user=ctx.user, x_company_id=target.id, db=db)
    return MeResponse(
        user=serialize_user(new_ctx.user),
        active_company=CompanyOut.model_validate(new_ctx.company),
        accessible_companies=[CompanyOut.model_validate(c) for c in companies],
        roles=new_ctx.roles,
        permissions=sorted(new_ctx.permissions),
    )
