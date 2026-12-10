"""Phase 7: AI-Powered Emergency Supply Chain & Inventory Management."""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.security import ROLE_AUTHORITY, ROLE_RESPONDER, ROLE_SUPPLIER, require_roles
from app.models.db_models import InventoryItem, Supplier, User

router = APIRouter(prefix="/api/v1/supply", tags=["Supply Chain & Inventory"])


class InventoryUpdate(BaseModel):
    quantity_available: int


class InventoryCreate(BaseModel):
    supplier_id: int
    item_name: str
    category: str
    quantity_available: int
    unit: str = "units"
    reorder_threshold: int = 50


@router.get("/suppliers")
def list_suppliers(db: Session = Depends(get_db)):
    suppliers = db.query(Supplier).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "zone": s.zone,
            "node_name": s.node_name,
            "lat": s.lat,
            "lng": s.lng,
            "contact": s.contact,
            "is_simulated": s.is_simulated,
        }
        for s in suppliers
    ]


@router.get("/inventory")
def list_inventory(category: Optional[str] = None, shortage_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(InventoryItem)
    if category:
        q = q.filter(InventoryItem.category == category)
    items = q.all()

    results = []
    for item in items:
        net_available = max(0, item.quantity_available - item.reserved_quantity)
        is_shortage = net_available <= item.reorder_threshold
        if shortage_only and not is_shortage:
            continue
        results.append(
            {
                "id": item.id,
                "supplier_id": item.supplier_id,
                "supplier_name": item.supplier.name if item.supplier else "Unknown",
                "supplier_zone": item.supplier.zone if item.supplier else "Unknown",
                "item_name": item.item_name,
                "category": item.category,
                "quantity_available": item.quantity_available,
                "reserved_quantity": item.reserved_quantity,
                "net_available": net_available,
                "unit": item.unit,
                "reorder_threshold": item.reorder_threshold,
                "is_shortage": is_shortage,
                "updated_at": item.updated_at.isoformat() if item.updated_at else None,
            }
        )
    return results


@router.post("/inventory", status_code=201)
def add_inventory_item(
    payload: InventoryCreate,
    current_user: User = Depends(require_roles([ROLE_SUPPLIER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    supplier = db.query(Supplier).filter(Supplier.id == payload.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    item = InventoryItem(
        supplier_id=payload.supplier_id,
        item_name=payload.item_name,
        category=payload.category,
        quantity_available=payload.quantity_available,
        unit=payload.unit,
        reorder_threshold=payload.reorder_threshold,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "item_name": item.item_name, "quantity_available": item.quantity_available}


@router.patch("/inventory/{item_id}")
def update_inventory_stock(
    item_id: int,
    payload: InventoryUpdate,
    current_user: User = Depends(require_roles([ROLE_SUPPLIER, ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    if payload.quantity_available < 0:
        raise HTTPException(status_code=400, detail="Quantity cannot be negative")

    item.quantity_available = payload.quantity_available
    item.updated_at = datetime.now(timezone.utc)
    db.commit()

    record_audit_log(
        db, current_user.id, current_user.role, "INVENTORY_UPDATED",
        "inventory_item", str(item.id),
        f"Updated {item.item_name} stock to {item.quantity_available} {item.unit}",
    )
    return {"id": item.id, "quantity_available": item.quantity_available}
