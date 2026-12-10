"""Phase 8: Vehicle Tracking, Delivery Coordination & Human-in-the-Loop Approval Queue."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import (
    ROLE_AUTHORITY,
    ROLE_DELIVERY,
    ROLE_RESPONDER,
    ROLE_SUPPLIER,
    require_roles,
)
from app.models.db_models import (
    ApprovalItem,
    DeliveryOrder,
    HelpRequest,
    InventoryItem,
    User,
    Vehicle,
)

router = APIRouter(prefix="/api/v1/logistics", tags=["Vehicle & Delivery Coordination"])


class OrderProposeRequest(BaseModel):
    help_request_id: Optional[int] = None
    supplier_id: int
    inventory_item_id: int
    vehicle_id: Optional[int] = None
    quantity: int = Field(..., ge=1, le=100000)
    destination_zone: str = Field(..., min_length=2, max_length=120)
    route_summary: Optional[str] = Field(default=None, max_length=500)
    eta_minutes: int = Field(default=35, ge=1, le=1440)


class ApprovalDecision(BaseModel):
    decision: str  # approved | rejected


class DeliveryStatusUpdate(BaseModel):
    status: str  # in_transit | delivered | delayed


@router.get("/vehicles")
def list_vehicles(
    current_user: User = Depends(require_roles([ROLE_DELIVERY, ROLE_RESPONDER, ROLE_AUTHORITY, ROLE_SUPPLIER])),
    db: Session = Depends(get_db),
):
    vehicles = db.query(Vehicle).all()
    return [
        {
            "id": v.id,
            "callsign": v.callsign,
            "vehicle_type": v.vehicle_type,
            "driver_name": v.driver_name,
            "status": v.status,
            "current_zone": v.current_zone,
            "lat": v.lat,
            "lng": v.lng,
            "capacity_units": v.capacity_units,
            "is_simulated": v.is_simulated,
            "updated_at": v.updated_at.isoformat() if v.updated_at else None,
        }
        for v in vehicles
    ]


@router.post("/vehicles/simulate-tick")
def simulate_gps_tick(
    current_user: User = Depends(require_roles([ROLE_DELIVERY, ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    """Move en_route/assigned vehicles slightly in the Chennai demo area to simulate live GPS."""
    vehicles = db.query(Vehicle).filter(Vehicle.status.in_(["en_route", "assigned"])).all()
    moved = 0
    for v in vehicles:
        v.lat = round(v.lat + 0.0025, 6)
        v.lng = round(v.lng + 0.0020, 6)
        v.updated_at = datetime.now(timezone.utc)
        moved += 1
    db.commit()
    return {"simulated_gps_updates": moved, "data_source": "SIMULATED DEMO DATA"}


@router.get("/orders")
def list_delivery_orders(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles([ROLE_DELIVERY, ROLE_RESPONDER, ROLE_AUTHORITY, ROLE_SUPPLIER])),
    db: Session = Depends(get_db),
):
    orders = (
        db.query(DeliveryOrder)
        .order_by(DeliveryOrder.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": o.id,
            "help_request_id": o.help_request_id,
            "supplier_id": o.supplier_id,
            "inventory_item_id": o.inventory_item_id,
            "vehicle_id": o.vehicle_id,
            "quantity": o.quantity,
            "destination_zone": o.destination_zone,
            "route_summary": o.route_summary,
            "eta_minutes": o.eta_minutes,
            "status": o.status,
            "approved_by": o.approved_by,
            "is_simulated": o.is_simulated,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in orders
    ]


@router.post("/orders/propose", status_code=201)
def propose_delivery_order(
    payload: OrderProposeRequest,
    current_user: User = Depends(require_roles([ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    if payload.help_request_id is not None:
        existing = (
            db.query(DeliveryOrder)
            .filter(
                DeliveryOrder.help_request_id == payload.help_request_id,
                DeliveryOrder.status != "rejected",
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"Delivery order #{existing.id} already exists for help request #{payload.help_request_id}",
            )

    item = db.query(InventoryItem).filter(InventoryItem.id == payload.inventory_item_id).first()
    if not item or (item.quantity_available - item.reserved_quantity) < payload.quantity:
        raise HTTPException(status_code=400, detail="Insufficient unreserved inventory")

    item.reserved_quantity += payload.quantity

    order = DeliveryOrder(
        help_request_id=payload.help_request_id,
        supplier_id=payload.supplier_id,
        inventory_item_id=payload.inventory_item_id,
        vehicle_id=payload.vehicle_id,
        quantity=payload.quantity,
        destination_zone=payload.destination_zone.strip(),
        route_summary=payload.route_summary or "Pending SafeRoute verification",
        eta_minutes=payload.eta_minutes,
        status="pending_approval",
        is_simulated=True,
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    approval = ApprovalItem(
        action_type="vehicle_dispatch",
        proposed_by_agent="Resource Allocation & Logistics Agents",
        title=f"Dispatch {payload.quantity} {item.unit} of {item.item_name} to {payload.destination_zone}",
        details=f"Order #{order.id} | Route: {order.route_summary} | ETA: {order.eta_minutes} min",
        reference_id=order.id,
        status="pending",
    )
    db.add(approval)
    db.commit()

    return {"order_id": order.id, "approval_id": approval.id, "status": order.status}


@router.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    payload: DeliveryStatusUpdate,
    current_user: User = Depends(require_roles([ROLE_DELIVERY, ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    if payload.status not in {"in_transit", "delivered", "delayed"}:
        raise HTTPException(status_code=400, detail="Invalid delivery status")
    order = db.query(DeliveryOrder).filter(DeliveryOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status in ("pending_approval", "rejected"):
        raise HTTPException(status_code=400, detail="Order requires human approval before dispatch")

    order.status = payload.status
    if order.vehicle_id:
        vehicle = db.query(Vehicle).filter(Vehicle.id == order.vehicle_id).first()
        if vehicle:
            vehicle.status = "available" if payload.status == "delivered" else (
                "delayed" if payload.status == "delayed" else "en_route"
            )
    if payload.status == "delivered" and order.help_request_id:
        hr = db.query(HelpRequest).filter(HelpRequest.id == order.help_request_id).first()
        if hr:
            hr.status = "fulfilled"
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "DELIVERY_STATUS_UPDATED",
        "delivery_order", str(order.id), f"Order #{order.id} marked {order.status}",
    )
    return {"id": order.id, "status": order.status}


@router.get("/approvals")
def list_approvals(
    status: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_roles([ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    q = db.query(ApprovalItem)
    if status:
        q = q.filter(ApprovalItem.status == status)
    items = q.order_by(ApprovalItem.created_at.desc()).offset(offset).limit(limit).all()
    return [
        {
            "id": a.id,
            "action_type": a.action_type,
            "proposed_by_agent": a.proposed_by_agent,
            "title": a.title,
            "details": a.details,
            "reference_id": a.reference_id,
            "status": a.status,
            "reviewed_by": a.reviewed_by,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in items
    ]


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: int,
    payload: ApprovalDecision,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    if payload.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")

    approval = db.query(ApprovalItem).filter(ApprovalItem.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval item not found")
    if approval.status != "pending":
        raise HTTPException(status_code=400, detail="Approval item already decided")

    approval.status = payload.decision
    approval.reviewed_by = current_user.name

    if approval.reference_id and approval.action_type in ("vehicle_dispatch", "supply_order"):
        order = db.query(DeliveryOrder).filter(DeliveryOrder.id == approval.reference_id).first()
        if order:
            if payload.decision == "approved":
                order.status = "in_transit"
                order.approved_by = current_user.name
                item = db.query(InventoryItem).filter(InventoryItem.id == order.inventory_item_id).first()
                if item:
                    item.quantity_available = max(0, item.quantity_available - order.quantity)
                    item.reserved_quantity = max(0, item.reserved_quantity - order.quantity)
                if order.vehicle_id:
                    v = db.query(Vehicle).filter(Vehicle.id == order.vehicle_id).first()
                    if v:
                        v.status = "en_route"
                if order.help_request_id:
                    hr = db.query(HelpRequest).filter(HelpRequest.id == order.help_request_id).first()
                    if hr:
                        hr.status = "in_progress"
            else:
                order.status = "rejected"
                item = db.query(InventoryItem).filter(InventoryItem.id == order.inventory_item_id).first()
                if item:
                    item.reserved_quantity = max(0, item.reserved_quantity - order.quantity)

    db.commit()
    record_audit_log(
        db, current_user.id, current_user.role, f"APPROVAL_{payload.decision.upper()}",
        "approval_item", str(approval.id),
        f"{current_user.name} {payload.decision}: {approval.title}",
    )
    return {"id": approval.id, "status": approval.status, "reviewed_by": approval.reviewed_by}
