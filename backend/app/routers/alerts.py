"""Phase 3: Smart Disaster Detection, Weather Snapshot, and Early Warning Alert APIs."""

from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import ROLE_AUTHORITY, ROLE_RESPONDER, require_roles
from app.models.db_models import Alert, User

router = APIRouter(prefix="/api/v1/alerts", tags=["Early Warning & Alerts"])

VALID_SEVERITIES = {"Informational", "Advisory", "Warning", "Critical"}


class AlertCreate(BaseModel):
    title: str
    message: str
    disaster_type: str = "flood"
    severity: str = "Warning"
    region: str = "Chennai"
    zone: str
    source: str = "State Disaster Management Authority (SDMA)"
    expires_hours: int = 12


class AlertStatusUpdate(BaseModel):
    status: str  # active | updated | expired
    severity: Optional[str] = None
    message: Optional[str] = None


@router.get("/weather-snapshot")
def get_weather_snapshot(region: str = "Chennai"):
    """
    Returns current weather & risk indicators.
    Explicitly marked as SIMULATED DEMO DATA with fallback behavior.
    """
    return {
        "data_source": "SIMULATED DEMO DATA (IMD / OpenWeather Offline Fallback)",
        "region": region,
        "condition": "Heavy Monsoon Downpour & Urban Waterlogging Risk",
        "rainfall_mm_hr": 68.4,
        "wind_kmh": 42.0,
        "river_level_status": "Above Danger Mark (Adyar & Cooum Basins)",
        "forecast_next_6h": "Continued intense rain (110-140mm expected)",
        "is_live_api": False,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("")
def list_alerts(
    region: Optional[str] = None,
    severity: Optional[str] = None,
    disaster_type: Optional[str] = None,
    status: Optional[str] = None,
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

    alerts = query.order_by(Alert.created_at.desc()).all()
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
        title=payload.title,
        message=payload.message,
        disaster_type=payload.disaster_type,
        severity=payload.severity,
        region=payload.region,
        zone=payload.zone,
        source=payload.source,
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
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = payload.status
    if payload.severity and payload.severity in VALID_SEVERITIES:
        alert.severity = payload.severity
    if payload.message:
        alert.message = payload.message
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "ALERT_UPDATED",
        "alert", str(alert.id),
        f"Updated alert status to {alert.status}",
    )
    return {"id": alert.id, "status": alert.status}
