"""
SurakshaGrid Backend - Full Multi-Phase Application
---------------------------------------------------
Registers all routers (Auth/RBAC, Alerts, Feed, SafeRoute, Assistance,
Supply, Logistics, Multi-Agent Orchestrator), security headers, and SQL-optimized summary.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import ALLOWED_ORIGINS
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
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def safe_global_exception_handler(request: Request, exc: Exception):
    """Prevent internal stack traces or SQL details from leaking to API clients."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred."},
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
    severity_rows = (
        db.query(Alert.severity, func.count(Alert.id))
        .filter(Alert.status == "active")
        .group_by(Alert.severity)
        .all()
    )
    counts = {"critical": 0, "warning": 0, "advisory": 0, "informational": 0}
    for sev, cnt in severity_rows:
        key = sev.lower()
        if key in counts:
            counts[key] = cnt

    shortages = (
        db.query(func.count(InventoryItem.id))
        .filter((InventoryItem.quantity_available - InventoryItem.reserved_quantity) <= InventoryItem.reorder_threshold)
        .scalar()
        or 0
    )

    return {
        "data_source": "SIMULATED DEMO DATA",
        "region": "Chennai, Tamil Nadu, India",
        "scenario": "North-East Monsoon Heavy Rainfall & Urban Flood Emergency",
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "alert_counts": counts,
        "metrics": {
            "pending_help_requests": db.query(func.count(HelpRequest.id)).filter(HelpRequest.status == "pending").scalar() or 0,
            "pending_community_moderation": db.query(func.count(FeedPost.id)).filter(FeedPost.channel == "community", FeedPost.verification_status == "pending").scalar() or 0,
            "pending_approvals": db.query(func.count(ApprovalItem.id)).filter(ApprovalItem.status == "pending").scalar() or 0,
            "available_vehicles": db.query(func.count(Vehicle.id)).filter(Vehicle.status == "available").scalar() or 0,
            "active_deliveries": db.query(func.count(DeliveryOrder.id)).filter(DeliveryOrder.status == "in_transit").scalar() or 0,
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
