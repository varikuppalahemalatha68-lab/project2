"""Authentication, registration, location consent, admin user management, and audit log endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.core.security import (
    ALL_ROLES,
    ROLE_ADMIN,
    ROLE_AUTHORITY,
    ROLE_PUBLIC,
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.models.db_models import AuditLog, User

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & RBAC"])


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=180)
    password: str = Field(..., min_length=8, max_length=128)
    organization: Optional[str] = Field(default=None, max_length=150)
    location_consent: bool = False
    preferred_region: str = Field(default="Chennai", min_length=2, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=180)
    password: str = Field(..., min_length=1, max_length=128)


class ConsentUpdate(BaseModel):
    location_consent: bool
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    preferred_region: Optional[str] = Field(default=None, min_length=2, max_length=120)


class RoleUpdateRequest(BaseModel):
    role: str
    is_active: Optional[bool] = None


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "organization": user.organization,
        "is_verified_authority": user.is_verified_authority,
        "location_consent": user.location_consent,
        "preferred_region": user.preferred_region,
        "lat": user.lat if user.location_consent else None,
        "lng": user.lng if user.location_consent else None,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("auth_register", 10, 60))])
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Self-registration always creates a general_public account; elevated roles require admin approval."""
    normalized_email = payload.email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Valid email address required")

    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=ROLE_PUBLIC,
        organization=payload.organization.strip() if payload.organization else None,
        is_verified_authority=False,
        location_consent=payload.location_consent,
        preferred_region=payload.preferred_region.strip(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_log(
        db, user.id, user.role, "USER_REGISTERED", "user", str(user.id),
        f"Registered user {user.email} with role {user.role}",
    )
    token = create_access_token(user.id, user.role, user.email)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/login", dependencies=[Depends(rate_limit("auth_login", 20, 60))])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(user.id, user.role, user.email)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.patch("/consent")
def update_location_consent(
    payload: ConsentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.location_consent = payload.location_consent
    if payload.location_consent:
        current_user.lat = payload.lat
        current_user.lng = payload.lng
    else:
        current_user.lat = None
        current_user.lng = None
    if payload.preferred_region:
        current_user.preferred_region = payload.preferred_region.strip()
    db.commit()
    db.refresh(current_user)

    record_audit_log(
        db, current_user.id, current_user.role, "LOCATION_CONSENT_UPDATED",
        "user", str(current_user.id),
        f"Location consent set to {payload.location_consent}",
    )
    return serialize_user(current_user)


@router.patch("/users/{user_id}/role")
def admin_update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db),
):
    """Administrator-only endpoint to assign roles or deactivate accounts."""
    if payload.role not in ALL_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role specified")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    target.role = payload.role
    target.is_verified_authority = payload.role == ROLE_AUTHORITY
    if payload.is_active is not None:
        target.is_active = payload.is_active
    db.commit()
    db.refresh(target)

    record_audit_log(
        db, current_user.id, current_user.role, "USER_ROLE_UPDATED",
        "user", str(target.id),
        f"Updated role={target.role}, is_active={target.is_active}",
    )
    return serialize_user(target)


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": l.id,
            "actor_id": l.actor_id,
            "actor_role": l.actor_role,
            "action": l.action,
            "target_type": l.target_type,
            "target_id": l.target_id,
            "details": l.details,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]
