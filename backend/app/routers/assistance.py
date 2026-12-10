"""Phase 6: Emergency Assistance & Community Support APIs."""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.core.security import (
    ROLE_ADMIN,
    ROLE_AUTHORITY,
    ROLE_RESPONDER,
    get_current_user,
    require_roles,
)
from app.models.db_models import Facility, HelpRequest, User

router = APIRouter(prefix="/api/v1/assistance", tags=["Emergency Assistance"])

VALID_CATEGORIES = {
    "Medical assistance",
    "Food and drinking water",
    "Temporary shelter",
    "Rescue assistance",
    "Essential medicines",
    "Other emergency support",
}
VALID_STATUSES = {"pending", "assigned", "in_progress", "fulfilled"}


class HelpRequestCreate(BaseModel):
    category: str
    description: str = Field(..., min_length=5, max_length=2000)
    people_count: int = Field(default=1, ge=1, le=10000)
    zone: str = Field(..., min_length=2, max_length=120)
    location_consent: bool = False
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class HelpStatusUpdate(BaseModel):
    status: str  # pending | assigned | in_progress | fulfilled
    assigned_facility: Optional[str] = Field(default=None, max_length=160)


def compute_urgency(category: str, people_count: int, description: str) -> str:
    desc_lower = description.lower()
    if category in ("Rescue assistance", "Medical assistance") or any(
        w in desc_lower for w in ["trapped", "bleeding", "unconscious", "elderly", "infant", "urgent"]
    ):
        return "critical"
    if people_count >= 5 or category == "Essential medicines":
        return "high"
    if category in ("Food and drinking water", "Temporary shelter"):
        return "medium"
    return "low"


def serialize_help_request(r: HelpRequest) -> dict:
    return {
        "id": r.id,
        "requester_name": r.requester_name,
        "category": r.category,
        "description": r.description,
        "people_count": r.people_count,
        "zone": r.zone,
        "location_consent": r.location_consent,
        "lat": r.lat if r.location_consent else None,
        "lng": r.lng if r.location_consent else None,
        "urgency": r.urgency,
        "status": r.status,
        "assigned_facility": r.assigned_facility,
        "is_simulated": r.is_simulated,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }


@router.get("")
def list_help_requests(
    status: Optional[str] = None,
    urgency: Optional[str] = None,
    zone: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(HelpRequest)
    if current_user.role not in {ROLE_RESPONDER, ROLE_AUTHORITY, ROLE_ADMIN}:
        q = q.filter(HelpRequest.requester_id == current_user.id)
    if status:
        q = q.filter(HelpRequest.status == status)
    if urgency:
        q = q.filter(HelpRequest.urgency == urgency)
    if zone:
        q = q.filter(HelpRequest.zone.ilike(f"%{zone}%"))

    requests = q.order_by(HelpRequest.created_at.desc()).offset(offset).limit(limit).all()
    return [serialize_help_request(r) for r in requests]


@router.post("", status_code=201, dependencies=[Depends(rate_limit("help_request", 15, 60))])
def submit_help_request(
    payload: HelpRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid assistance category")

    urgency = compute_urgency(payload.category, payload.people_count, payload.description)

    facility_type = "hospital" if "Medical" in payload.category or "medicines" in payload.category else "relief_centre"
    facility = (
        db.query(Facility)
        .filter(Facility.zone.ilike(f"%{payload.zone.strip()}%"), Facility.available_slots > 0)
        .first()
        or db.query(Facility).filter(Facility.facility_type == facility_type, Facility.available_slots > 0).first()
    )

    req = HelpRequest(
        requester_id=current_user.id,
        requester_name=current_user.name,
        category=payload.category,
        description=payload.description.strip(),
        people_count=payload.people_count,
        zone=payload.zone.strip(),
        location_consent=payload.location_consent,
        lat=payload.lat if payload.location_consent else None,
        lng=payload.lng if payload.location_consent else None,
        urgency=urgency,
        status="pending",
        assigned_facility=facility.name if facility else None,
        is_simulated=True,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return serialize_help_request(req)


@router.patch("/{request_id}")
def update_help_request(
    request_id: int,
    payload: HelpStatusUpdate,
    current_user: User = Depends(require_roles([ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
    req = db.query(HelpRequest).filter(HelpRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Help request not found")

    req.status = payload.status
    if payload.assigned_facility:
        req.assigned_facility = payload.assigned_facility.strip()
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "HELP_REQUEST_UPDATED",
        "help_request", str(req.id), f"Updated status to {req.status}",
    )
    return serialize_help_request(req)
