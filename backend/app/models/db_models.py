"""SQLAlchemy ORM models for all SurakshaGrid modules (SQLite & PostgreSQL compatible)."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="general_public")
    organization = Column(String(150), nullable=True)
    is_verified_authority = Column(Boolean, default=False)
    location_consent = Column(Boolean, default=False)
    preferred_region = Column(String(120), default="Chennai")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    actor_role = Column(String(50), nullable=False)
    action = Column(String(120), nullable=False)
    target_type = Column(String(80), nullable=False)
    target_id = Column(String(80), nullable=False)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    disaster_type = Column(String(60), nullable=False)  # flood, cyclone, earthquake, etc.
    severity = Column(String(30), nullable=False)  # Informational, Advisory, Warning, Critical
    region = Column(String(120), nullable=False, index=True)
    zone = Column(String(120), nullable=False)
    source = Column(String(150), nullable=False)
    status = Column(String(30), default="active")  # active, updated, expired
    is_simulated = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    expires_at = Column(DateTime(timezone=True), nullable=True)


class FeedPost(Base):
    __tablename__ = "feed_posts"

    id = Column(Integer, primary_key=True, index=True)
    channel = Column(String(20), nullable=False, index=True)  # official | community
    category = Column(String(60), nullable=False)  # weather_warning, flood_update, road_closure, rescue, food_water, shelter
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    region = Column(String(120), nullable=False)
    zone = Column(String(120), nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    media_url = Column(String(300), nullable=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    author_name = Column(String(120), nullable=False)
    author_badge = Column(String(80), nullable=True)  # e.g., "NDMA Verified", "IMD"
    verification_status = Column(String(30), default="pending")  # verified | pending | disputed
    ai_moderation_notes = Column(Text, nullable=True)
    urgency_score = Column(Integer, default=1)  # 1-5
    is_duplicate = Column(Boolean, default=False)
    is_simulated = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class RoadSegment(Base):
    __tablename__ = "road_segments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    from_node = Column(String(80), nullable=False)
    to_node = Column(String(80), nullable=False)
    distance_km = Column(Float, nullable=False, default=2.0)
    # CRITICAL SAFETY RULE: CONFIRMED_SAFE | HAZARD_REPORTED | UNKNOWN
    safety_status = Column(String(30), nullable=False, default="UNKNOWN")
    hazard_reason = Column(String(200), nullable=True)
    source = Column(String(150), nullable=False, default="Unverified")
    start_lat = Column(Float, nullable=False)
    start_lng = Column(Float, nullable=False)
    end_lat = Column(Float, nullable=False)
    end_lng = Column(Float, nullable=False)
    is_simulated = Column(Boolean, default=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now)


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    facility_type = Column(String(50), nullable=False)  # hospital | shelter | relief_centre
    node_name = Column(String(80), nullable=False)
    zone = Column(String(120), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    capacity = Column(Integer, default=100)
    available_slots = Column(Integer, default=50)
    contact = Column(String(80), nullable=True)
    is_simulated = Column(Boolean, default=True)


class HelpRequest(Base):
    __tablename__ = "help_requests"

    id = Column(Integer, primary_key=True, index=True)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    requester_name = Column(String(120), nullable=False)
    category = Column(String(60), nullable=False)
    description = Column(Text, nullable=False)
    people_count = Column(Integer, default=1)
    zone = Column(String(120), nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    location_consent = Column(Boolean, default=False)
    urgency = Column(String(30), default="high")  # low | medium | high | critical
    status = Column(String(30), default="pending")  # pending | assigned | in_progress | fulfilled
    assigned_facility = Column(String(160), nullable=True)
    is_simulated = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    zone = Column(String(120), nullable=False)
    node_name = Column(String(80), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    contact = Column(String(100), nullable=True)
    is_simulated = Column(Boolean, default=True)

    inventory_items = relationship("InventoryItem", back_populates="supplier")


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    item_name = Column(String(120), nullable=False)
    category = Column(String(60), nullable=False)  # food | water | medicine | clothing | emergency_kit
    quantity_available = Column(Integer, nullable=False, default=0)
    reserved_quantity = Column(Integer, nullable=False, default=0)
    unit = Column(String(40), nullable=False, default="units")
    reorder_threshold = Column(Integer, nullable=False, default=50)
    updated_at = Column(DateTime(timezone=True), default=utc_now)

    supplier = relationship("Supplier", back_populates="inventory_items")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    callsign = Column(String(60), unique=True, nullable=False)
    vehicle_type = Column(String(60), nullable=False)  # Relief Truck | Rescue Boat | Ambulance | Van
    driver_name = Column(String(120), nullable=False)
    status = Column(String(30), default="available")  # available | assigned | en_route | delayed
    current_zone = Column(String(120), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    capacity_units = Column(Integer, default=500)
    is_simulated = Column(Boolean, default=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now)


class DeliveryOrder(Base):
    __tablename__ = "delivery_orders"

    id = Column(Integer, primary_key=True, index=True)
    help_request_id = Column(Integer, ForeignKey("help_requests.id"), nullable=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    quantity = Column(Integer, nullable=False)
    destination_zone = Column(String(120), nullable=False)
    route_summary = Column(Text, nullable=True)
    eta_minutes = Column(Integer, nullable=True)
    status = Column(String(40), default="pending_approval")  # pending_approval | approved | in_transit | delivered | rejected
    approved_by = Column(String(120), nullable=True)
    is_simulated = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class ApprovalItem(Base):
    __tablename__ = "approval_items"

    id = Column(Integer, primary_key=True, index=True)
    action_type = Column(String(80), nullable=False)  # vehicle_dispatch | supply_order | alert_escalation
    proposed_by_agent = Column(String(100), nullable=False)
    title = Column(String(200), nullable=False)
    details = Column(Text, nullable=False)
    reference_id = Column(Integer, nullable=True)
    status = Column(String(30), default="pending")  # pending | approved | rejected
    reviewed_by = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AgentRunLog(Base):
    __tablename__ = "agent_run_logs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(60), index=True, nullable=False)
    agent_name = Column(String(100), nullable=False)
    step_order = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False)
    summary = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(64), unique=True, index=True, nullable=False)
    revoked_at = Column(DateTime(timezone=True), default=utc_now)


class FailedLoginAttempt(Base):
    __tablename__ = "failed_login_attempts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(180), unique=True, index=True, nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
