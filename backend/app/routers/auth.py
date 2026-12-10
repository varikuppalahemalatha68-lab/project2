"""Authentication, registration, location consent, and audit log endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import (
    ALL_ROLES,
    ROLE_ADMIN,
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
    name: str
    email: str
    password: str
    role: str = ROLE_PUBLIC
    organization: Optional[str] = None
    location_consent: bool = False
    preferred_region: str = "Chennai"


class LoginRequest(BaseModel):
    email: str
    password: str


class ConsentUpdate(BaseModel):
    location_consent: bool
    lat: Optional[float] = None
    lng: Optional[float] = None
    preferred_region: Optional[str] = None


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


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if payload.role not in ALL_ROLES:
        raise HTTPException(status_code=400, detail="Invalid role specified")
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        name=payload.name,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        organization=payload.organization,
        is_verified_authority=(payload.role == "verified_authority"),
        location_consent=payload.location_consent,
        preferred_region=payload.preferred_region,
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


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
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
        # Clear stored coordinates when consent is revoked
        current_user.lat = None
        current_user.lng = None
    if payload.preferred_region:
        current_user.preferred_region = payload.preferred_region
    db.commit()
    db.refresh(current_user)

    record_audit_log(
        db, current_user.id, current_user.role, "LOCATION_CONSENT_UPDATED",
        "user", str(current_user.id),
        f"Location consent set to {payload.location_consent}",
    )
    return serialize_user(current_user)


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 50,
    current_user: User = Depends(require_roles([ROLE_ADMIN, "verified_authority"])),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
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
