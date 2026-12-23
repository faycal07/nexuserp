from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import ALL_PERMISSION_CODES
from app.core.security import decode_token
from app.db.session import get_db
from app.models.core import AuditLog, Company, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AccessContext:
    user: User
    company: Company
    roles: list[str]
    permissions: set[str]

    def can(self, permission_code: str) -> bool:
        return self.user.is_superuser or permission_code in self.permissions


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        payload = decode_token(credentials.credentials)
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    user = db.get(User, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


def get_accessible_companies(db: Session, user: User) -> list[Company]:
    if user.is_superuser:
        return list(
            db.scalars(select(Company).where(Company.is_active.is_(True)).order_by(Company.id))
        )
    seen: dict[int, Company] = {}
    for membership in user.memberships:
        if membership.company and membership.company.is_active:
            seen[membership.company.id] = membership.company
    return sorted(seen.values(), key=lambda c: c.id)


def get_access_context(
    user: User = Depends(get_current_user),
    x_company_id: int | None = Header(default=None, alias="X-Company-Id"),
    db: Session = Depends(get_db),
) -> AccessContext:
    companies = get_accessible_companies(db, user)
    if not companies:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active company assigned to this user",
        )

    active_company: Company | None = None
    if x_company_id is not None:
        active_company = next((c for c in companies if c.id == x_company_id), None)
        if not active_company:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied for the requested company",
            )
    elif user.default_company_id:
        active_company = next((c for c in companies if c.id == user.default_company_id), None)

    if active_company is None:
        active_company = companies[0]

    if user.is_superuser:
        roles = ["Super Admin"]
        perms = set(ALL_PERMISSION_CODES)
    else:
        role_names: set[str] = set()
        perms = set()
        for membership in user.memberships:
            if membership.company_id == active_company.id and membership.role:
                role_names.add(membership.role.name)
                for p in membership.role.permissions:
                    perms.add(p.code)
        roles = sorted(role_names)

    return AccessContext(
        user=user,
        company=active_company,
        roles=roles,
        permissions=perms,
    )


def require_permission(permission_code: str):
    def _checker(ctx: AccessContext = Depends(get_access_context)) -> AccessContext:
        if not ctx.can(permission_code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission_code}",
            )
        return ctx

    return _checker


def record_audit(
    db: Session,
    ctx: AccessContext,
    action: str,
    entity_type: str,
    entity_id: str | int | None,
    summary: str,
    details: dict[str, Any] | None = None,
) -> None:
    log = AuditLog(
        company_id=ctx.company.id,
        user_id=ctx.user.id,
        user_email=ctx.user.email,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        summary=summary,
        details=details,
    )
    db.add(log)
