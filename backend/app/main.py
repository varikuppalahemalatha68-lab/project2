"""
SurakshaGrid Backend - Full Multi-Phase Application
---------------------------------------------------
Registers all routers (Auth/RBAC, Alerts, Feed, SafeRoute, Assistance,
Supply, Logistics, Multi-Agent Orchestrator) and seeds the Chennai Flood Demo.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine, get_db
from app.models.db_models import (
    Alert,
    ApprovalItem,
    DeliveryOrder,
    FeedPost,
    HelpRequest,
    InventoryItem,
    Vehicle,
)
from app.routers import agents, alerts, assistance, auth, feed, logistics, saferoute, supply
from app.seed_demo import seed_chennai_demo


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_chennai_demo(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SurakshaGrid API",
    description="AI-Powered Global Disaster Intelligence, Emergency Response & Supply Chain Coordination Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(alerts.router)
app.include_router(feed.router)
app.include_router(saferoute.router)
app.include_router(assistance.router)
app.include_router(supply.router)
app.include_router(logistics.router)
app.include_router(agents.router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "SurakshaGrid API",
        "phase": "All Phases (1-10) Active",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    active_alerts = db.query(Alert).filter(Alert.status == "active").all()
    counts = {"critical": 0, "warning": 0, "advisory": 0, "informational": 0}
    for a in active_alerts:
        key = a.severity.lower()
        if key in counts:
            counts[key] += 1

    shortages = sum(
        1
        for i in db.query(InventoryItem).all()
        if (i.quantity_available - i.reserved_quantity) <= i.reorder_threshold
    )

    return {
        "data_source": "SIMULATED DEMO DATA",
        "region": "Chennai, Tamil Nadu, India",
        "scenario": "North-East Monsoon Heavy Rainfall & Urban Flood Emergency",
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "alert_counts": counts,
        "metrics": {
            "pending_help_requests": db.query(HelpRequest).filter(HelpRequest.status == "pending").count(),
            "pending_community_moderation": db.query(FeedPost).filter(FeedPost.channel == "community", FeedPost.verification_status == "pending").count(),
            "pending_approvals": db.query(ApprovalItem).filter(ApprovalItem.status == "pending").count(),
            "available_vehicles": db.query(Vehicle).filter(Vehicle.status == "available").count(),
            "active_deliveries": db.query(DeliveryOrder).filter(DeliveryOrder.status == "in_transit").count(),
            "supply_shortages": shortages,
        },
        "active_modules": [
            {"id": "alerts", "name": "Early Warning & Alerts", "status": "Active"},
            {"id": "feed", "name": "Official & Community Feed", "status": "Active"},
            {"id": "saferoute", "name": "SafeRoute Navigation", "status": "Active"},
            {"id": "assistance", "name": "Emergency Assistance", "status": "Active"},
            {"id": "supply", "name": "Supply Chain & Inventory", "status": "Active"},
            {"id": "logistics", "name": "Vehicle & Delivery Tracking", "status": "Active"},
            {"id": "agents", "name": "10-Agent LangGraph Orchestrator", "status": "Active"},
        ],
    }
