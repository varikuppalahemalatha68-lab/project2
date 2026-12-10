"""Authentication, registration, brute-force protection, secure logout, location consent, and admin tools."""

from datetime import datetime, timedelta, timezone
import os
import sqlite3
from typing import Optional
import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.config import ALGORITHM, DATABASE_URL, SECRET_KEY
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
    security_scheme,
    validate_password_strength,
    verify_password,
)
from app.models.db_models import AuditLog, FailedLoginAttempt, RevokedToken, User

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & RBAC"])

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 5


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
    """Self-registration always creates a general_public account with strong password validation."""
    validate_password_strength(payload.password)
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
    email = payload.email.strip().lower()
    now = datetime.now(timezone.utc)

    tracker = db.query(FailedLoginAttempt).filter(FailedLoginAttempt.email == email).first()
    if tracker and tracker.locked_until:
        locked_until = tracker.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(
                status_code=429,
                detail="Account temporarily locked due to repeated failed login attempts. Try again later.",
            )

    user = db.query(User).filter(User.email == email).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        if not tracker:
            tracker = FailedLoginAttempt(email=email, attempts=1)
            db.add(tracker)
        else:
            tracker.attempts += 1
            if tracker.attempts >= MAX_FAILED_LOGINS:
                tracker.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if tracker:
        tracker.attempts = 0
        tracker.locked_until = None
        db.commit()

    token = create_access_token(user.id, user.role, user.email)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@router.post("/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the current JWT token so it cannot be reused after logout."""
    if credentials:
        try:
            payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
            jti = payload.get("jti")
            if jti and not db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
                db.add(RevokedToken(jti=jti))
                db.commit()
        except jwt.PyJWTError:
            pass
    record_audit_log(
        db, current_user.id, current_user.role, "USER_LOGOUT",
        "user", str(current_user.id), "JWT token revoked on logout",
    )
    return {"status": "logged_out"}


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


@router.post("/admin/backup")
def backup_database(
    current_user: User = Depends(require_roles([ROLE_ADMIN])),
    db: Session = Depends(get_db),
):
    """Create a safe SQLite backup snapshot (for SQLite deployments)."""
    if not DATABASE_URL.startswith("sqlite:///"):
        return {"status": "skipped", "detail": "Automated snapshot managed by PostgreSQL host"}

    src_path = DATABASE_URL.replace("sqlite:///", "", 1)
    if not os.path.exists(src_path):
        raise HTTPException(status_code=404, detail="Database file not found")

    os.makedirs("backups", exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dst_path = os.path.join("backups", f"surakshagrid_{ts}.db")

    src_conn = sqlite3.connect(src_path)
    dst_conn = sqlite3.connect(dst_path)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    record_audit_log(
        db, current_user.id, current_user.role, "DATABASE_BACKUP_CREATED",
        "database", dst_path, "Admin created SQLite backup snapshot",
    )
    return {"status": "ok", "backup_file": dst_path}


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
