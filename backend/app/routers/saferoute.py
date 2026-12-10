"""Phase 5: AI-Powered SafeRoute Navigation & Road Condition Reporting."""

from datetime import datetime, timezone
import heapq
from typing import Dict, List, Literal, Optional, Tuple
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import (
    ROLE_AUTHORITY,
    ROLE_RESPONDER,
    get_current_user,
    require_roles,
)
from app.models.db_models import Facility, RoadSegment, User

router = APIRouter(prefix="/api/v1/saferoute", tags=["SafeRoute Navigation"])


class RoadReportRequest(BaseModel):
    road_id: int = Field(..., ge=1)
    condition: Literal["flooded", "blocked", "clear"]
    reason: Optional[str] = Field(default=None, max_length=200)


class RoadVerifyRequest(BaseModel):
    safety_status: Literal["CONFIRMED_SAFE", "HAZARD_REPORTED", "UNKNOWN"]
    hazard_reason: Optional[str] = Field(default=None, max_length=200)


def compute_safe_route(
    segments: List[RoadSegment],
    origin_node: str,
    destination_node: str,
    allow_unknown: bool = True,
) -> dict:
    """
    Dijkstra shortest-path finder with strict safety rules:
    - Never uses HAZARD_REPORTED roads.
    - Strongly prefers CONFIRMED_SAFE roads over UNKNOWN roads.
    - Never labels a route as CONFIRMED_SAFE if any segment is UNKNOWN.
    """
    graph: Dict[str, List[Tuple[str, float, RoadSegment]]] = {}
    for seg in segments:
        if seg.safety_status == "HAZARD_REPORTED":
            continue
        if seg.safety_status == "UNKNOWN" and not allow_unknown:
            continue
        # Penalize UNKNOWN segments so CONFIRMED_SAFE roads are always preferred
        weight = seg.distance_km if seg.safety_status == "CONFIRMED_SAFE" else seg.distance_km * 3.5
        graph.setdefault(seg.from_node, []).append((seg.to_node, weight, seg))
        graph.setdefault(seg.to_node, []).append((seg.from_node, weight, seg))

    if origin_node == destination_node:
        return {
            "found": True,
            "origin": origin_node,
            "destination": destination_node,
            "total_distance_km": 0.0,
            "route_safety": "CONFIRMED_SAFE",
            "safety_warning": None,
            "segments": [],
        }

    pq: List[Tuple[float, str, List[RoadSegment]]] = [(0.0, origin_node, [])]
    visited: Dict[str, float] = {}

    while pq:
        cost, node, path = heapq.heappop(pq)
        if node in visited and visited[node] <= cost:
            continue
        visited[node] = cost

        if node == destination_node:
            has_unknown = any(s.safety_status == "UNKNOWN" for s in path)
            route_safety = "CONTAINS_UNKNOWN_SEGMENTS" if has_unknown else "CONFIRMED_SAFE"
            warning = (
                "CAUTION: This route includes road segments with UNKNOWN conditions. "
                "Do not treat unverified roads as safe; follow official authority guidance."
                if has_unknown
                else "All segments on this route are verified CONFIRMED_SAFE."
            )
            return {
                "found": True,
                "origin": origin_node,
                "destination": destination_node,
                "total_distance_km": round(sum(s.distance_km for s in path), 2),
                "route_safety": route_safety,
                "safety_warning": warning,
                "segments": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "from_node": s.from_node,
                        "to_node": s.to_node,
                        "distance_km": s.distance_km,
                        "safety_status": s.safety_status,
                        "source": s.source,
                        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
                    }
                    for s in path
                ],
            }

        for nxt, weight, seg in graph.get(node, []):
            if nxt not in visited or cost + weight < visited[nxt]:
                heapq.heappush(pq, (cost + weight, nxt, path + [seg]))

    return {
        "found": False,
        "origin": origin_node,
        "destination": destination_node,
        "total_distance_km": None,
        "route_safety": "NO_VERIFIED_ROUTE",
        "safety_warning": "No passable route found avoiding reported hazards. Contact emergency services.",
        "segments": [],
    }


@router.get("/roads")
def list_roads(db: Session = Depends(get_db)):
    roads = db.query(RoadSegment).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "from_node": r.from_node,
            "to_node": r.to_node,
            "distance_km": r.distance_km,
            "safety_status": r.safety_status,
            "hazard_reason": r.hazard_reason,
            "source": r.source,
            "start_lat": r.start_lat,
            "start_lng": r.start_lng,
            "end_lat": r.end_lat,
            "end_lng": r.end_lng,
            "is_simulated": r.is_simulated,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in roads
    ]


@router.get("/facilities")
def list_facilities(facility_type: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Facility)
    if facility_type:
        q = q.filter(Facility.facility_type == facility_type)
    facilities = q.all()
    return [
        {
            "id": f.id,
            "name": f.name,
            "facility_type": f.facility_type,
            "node_name": f.node_name,
            "zone": f.zone,
            "lat": f.lat,
            "lng": f.lng,
            "capacity": f.capacity,
            "available_slots": f.available_slots,
            "contact": f.contact,
            "is_simulated": f.is_simulated,
        }
        for f in facilities
    ]


@router.get("/recommend")
def recommend_route(
    origin: str,
    destination: str,
    verified_only: bool = False,
    db: Session = Depends(get_db),
):
    segments = db.query(RoadSegment).all()
    return compute_safe_route(segments, origin, destination, allow_unknown=not verified_only)


@router.post("/report-road")
def report_road_condition(
    payload: RoadReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    road = db.query(RoadSegment).filter(RoadSegment.id == payload.road_id).first()
    if not road:
        raise HTTPException(status_code=404, detail="Road segment not found")

    if payload.condition in ("flooded", "blocked"):
        road.safety_status = "HAZARD_REPORTED"
        road.hazard_reason = payload.reason or f"Community reported: {payload.condition}"
    else:
        # CRITICAL SAFETY RULE: Community "clear" report cannot mark a road CONFIRMED_SAFE
        if road.safety_status != "CONFIRMED_SAFE":
            road.safety_status = "UNKNOWN"
            road.hazard_reason = "Community reported clear — awaiting official verification"

    road.source = f"Community Report ({current_user.name})"
    road.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(road)
    record_audit_log(
        db, current_user.id, current_user.role, "ROAD_CONDITION_REPORTED",
        "road_segment", str(road.id),
        f"Reported {payload.condition} on {road.name} (status={road.safety_status})",
    )
    return {"id": road.id, "safety_status": road.safety_status, "source": road.source}


@router.patch("/roads/{road_id}/verify")
def verify_road_status(
    road_id: int,
    payload: RoadVerifyRequest,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    if payload.safety_status not in {"CONFIRMED_SAFE", "HAZARD_REPORTED", "UNKNOWN"}:
        raise HTTPException(status_code=400, detail="Invalid safety_status")
    road = db.query(RoadSegment).filter(RoadSegment.id == road_id).first()
    if not road:
        raise HTTPException(status_code=404, detail="Road segment not found")

    road.safety_status = payload.safety_status
    road.hazard_reason = payload.hazard_reason
    road.source = f"{current_user.organization or 'Authority'} ({current_user.name})"
    road.updated_at = datetime.now(timezone.utc)
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "ROAD_STATUS_VERIFIED",
        "road_segment", str(road.id),
        f"Verified {road.name} as {road.safety_status}",
    )
    return {"id": road.id, "safety_status": road.safety_status}
