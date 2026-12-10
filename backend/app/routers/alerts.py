"""Phase 3: Smart Disaster Detection, Weather Snapshot, and Early Warning Alert APIs."""

from datetime import datetime, timedelta, timezone
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import ROLE_AUTHORITY, ROLE_RESPONDER, require_roles
from app.models.db_models import Alert, User

router = APIRouter(prefix="/api/v1/alerts", tags=["Early Warning & Alerts"])

VALID_SEVERITIES = {"Informational", "Advisory", "Warning", "Critical"}
VALID_STATUSES = {"active", "updated", "expired"}
_WEATHER_CACHE: dict[str, tuple[float, dict]] = {}
WEATHER_CACHE_TTL_SEC = 20.0


class AlertCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    message: str = Field(..., min_length=5, max_length=2000)
    disaster_type: str = Field(default="flood", min_length=2, max_length=60)
    severity: str = "Warning"
    region: str = Field(default="Chennai", min_length=2, max_length=120)
    zone: str = Field(..., min_length=2, max_length=120)
    source: str = Field(default="State Disaster Management Authority (SDMA)", min_length=2, max_length=150)
    expires_hours: int = Field(default=12, ge=1, le=168)


class AlertStatusUpdate(BaseModel):
    status: str  # active | updated | expired
    severity: Optional[str] = None
    message: Optional[str] = Field(default=None, min_length=5, max_length=2000)


@router.get("/weather-snapshot")
def get_weather_snapshot(region: str = Query(default="Chennai", min_length=2, max_length=120)):
    """
    Returns current weather & risk indicators with a 20s TTL cache.
    Explicitly marked as SIMULATED DEMO DATA with fallback behavior.
    """
    key = region.strip().lower()
    now_mono = time.monotonic()
    cached = _WEATHER_CACHE.get(key)
    if cached and (now_mono - cached[0]) < WEATHER_CACHE_TTL_SEC:
        return cached[1]

    snapshot = {
        "data_source": "SIMULATED DEMO DATA (IMD / OpenWeather Offline Fallback)",
        "region": region.strip(),
        "condition": "Heavy Monsoon Downpour & Urban Waterlogging Risk",
        "rainfall_mm_hr": 68.4,
        "wind_kmh": 42.0,
        "river_level_status": "Above Danger Mark (Adyar & Cooum Basins)",
        "forecast_next_6h": "Continued intense rain (110-140mm expected)",
        "is_live_api": False,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _WEATHER_CACHE[key] = (now_mono, snapshot)
    return snapshot


@router.get("")
def list_alerts(
    region: Optional[str] = None,
    severity: Optional[str] = None,
    disaster_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Alert)
    if region:
        query = query.filter(Alert.region.ilike(f"%{region}%"))
    if severity:
        query = query.filter(Alert.severity == severity)
    if disaster_type:
        query = query.filter(Alert.disaster_type == disaster_type)
    if status:
        query = query.filter(Alert.status == status)

    alerts = query.order_by(Alert.created_at.desc()).offset(offset).limit(limit).all()
    return [
        {
            "id": a.id,
            "title": a.title,
            "message": a.message,
            "disaster_type": a.disaster_type,
            "severity": a.severity,
            "region": a.region,
            "zone": a.zone,
            "source": a.source,
            "status": a.status,
            "is_simulated": a.is_simulated,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "expires_at": a.expires_at.isoformat() if a.expires_at else None,
        }
        for a in alerts
    ]


@router.post("", status_code=201)
def create_alert(
    payload: AlertCreate,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    if payload.severity not in VALID_SEVERITIES:
        raise HTTPException(status_code=400, detail="Invalid severity level")

    alert = Alert(
        title=payload.title.strip(),
        message=payload.message.strip(),
        disaster_type=payload.disaster_type.strip(),
        severity=payload.severity,
        region=payload.region.strip(),
        zone=payload.zone.strip(),
        source=payload.source.strip(),
        status="active",
        is_simulated=True,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=payload.expires_hours),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    record_audit_log(
        db, current_user.id, current_user.role, "ALERT_PUBLISHED",
        "alert", str(alert.id),
        f"Published {alert.severity} alert for {alert.zone}: {alert.title}",
    )
    return {"id": alert.id, "status": "created", "severity": alert.severity}


@router.patch("/{alert_id}")
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid alert status")
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = payload.status
    if payload.severity:
        if payload.severity not in VALID_SEVERITIES:
            raise HTTPException(status_code=400, detail="Invalid severity level")
        alert.severity = payload.severity
    if payload.message:
        alert.message = payload.message.strip()
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "ALERT_UPDATED",
        "alert", str(alert.id),
        f"Updated alert status to {alert.status}",
    )
    return {"id": alert.id, "status": alert.status}
