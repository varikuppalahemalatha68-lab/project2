"""Comprehensive end-to-end & security test suite covering Phases 1-10."""

import os
import tempfile
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from starlette.requests import Request

# Use an isolated temporary SQLite DB for tests
tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.name}"

from app.agents.orchestrator import run_multi_agent_cycle  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.rate_limit import clear_rate_limits, rate_limit  # noqa: E402
from app.core.security import (  # noqa: E402
    ROLE_ADMIN,
    ROLE_AUTHORITY,
    ROLE_DELIVERY,
    ROLE_PUBLIC,
    ROLE_RESPONDER,
    ROLE_SUPPLIER,
    require_roles,
)
from app.main import get_dashboard_summary, health_check  # noqa: E402
from app.models.db_models import HelpRequest, InventoryItem, RoadSegment, Supplier, User  # noqa: E402
from app.routers.alerts import (  # noqa: E402
    AlertCreate,
    AlertStatusUpdate,
    create_alert,
    get_weather_snapshot,
    list_alerts,
    update_alert_status,
)
from app.routers.assistance import HelpRequestCreate, HelpStatusUpdate, submit_help_request, update_help_request  # noqa: E402
from app.routers.auth import (  # noqa: E402
    ConsentUpdate,
    RegisterRequest,
    RoleUpdateRequest,
    admin_update_user_role,
    list_audit_logs,
    register,
    update_location_consent,
)
from app.routers.feed import (  # noqa: E402
    CommunityPostCreate,
    ModerationDecision,
    create_community_post,
    list_feed_posts,
    moderate_post,
)
from app.routers.logistics import (  # noqa: E402
    ApprovalDecision,
    DeliveryStatusUpdate,
    OrderProposeRequest,
    decide_approval,
    list_approvals,
    propose_delivery_order,
    simulate_gps_tick,
    update_order_status,
)
from app.routers.saferoute import (  # noqa: E402
    RoadReportRequest,
    RoadVerifyRequest,
    recommend_route,
    report_road_condition,
    verify_road_status,
)
from app.routers.supply import InventoryCreate, InventoryUpdate, add_inventory_item, list_inventory, update_inventory_stock  # noqa: E402
from app.seed_demo import seed_chennai_demo  # noqa: E402


@pytest.fixture(scope="module")
def db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_chennai_demo(session)
    yield session
    session.close()


def test_health_summary_and_weather_cache(db):
    h = health_check()
    assert h["status"] == "ok"

    summary = get_dashboard_summary(db=db)
    assert summary["data_source"] == "SIMULATED DEMO DATA"
    assert summary["region"] == "Chennai, Tamil Nadu, India"
    assert summary["alert_counts"]["critical"] >= 1

    w1 = get_weather_snapshot(region="Chennai")
    w2 = get_weather_snapshot(region="Chennai")
    assert w1["is_live_api"] is False
    assert w1["updated_at"] == w2["updated_at"]  # Cached within TTL


def test_registration_always_public_and_admin_role_upgrade(db):
    reg = register(
        RegisterRequest(name="New Citizen", email="newcitizen@demo.in", password="Password@123"),
        db=db,
    )
    assert reg["user"]["role"] == ROLE_PUBLIC
    assert reg["user"]["is_verified_authority"] is False

    admin = db.query(User).filter(User.email == "admin@demo.in").first()
    updated = admin_update_user_role(
        reg["user"]["id"],
        RoleUpdateRequest(role=ROLE_SUPPLIER, is_active=True),
        current_user=admin,
        db=db,
    )
    assert updated["role"] == ROLE_SUPPLIER


def test_location_consent_privacy(db):
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()
    revoked = update_location_consent(
        ConsentUpdate(location_consent=False, lat=13.0, lng=80.2),
        current_user=citizen,
        db=db,
    )
    assert revoked["location_consent"] is False
    assert revoked["lat"] is None
    assert revoked["lng"] is None


def test_rbac_and_alert_lifecycle(db):
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()
    authority = db.query(User).filter(User.email == "authority@demo.in").first()

    checker = require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])
    with pytest.raises(HTTPException) as exc:
        checker(current_user=citizen)
    assert exc.value.status_code == 403

    created = create_alert(
        AlertCreate(title="Official Test", message="Heavy rain warning in zone", zone="Velachery", severity="Warning"),
        current_user=authority,
        db=db,
    )
    assert created["status"] == "created"

    expired = update_alert_status(
        created["id"],
        AlertStatusUpdate(status="expired"),
        current_user=authority,
        db=db,
    )
    assert expired["status"] == "expired"


def test_input_validation_and_xss_blocking():
    with pytest.raises(ValidationError):
        CommunityPostCreate(
            category="flood_update",
            title="Bad media",
            content="Testing invalid url",
            zone="Velachery",
            media_url="javascript:alert(1)",
        )
    with pytest.raises(ValidationError):
        AlertCreate(title="Hi", message="No", zone="Velachery", severity="Warning")


def test_community_feed_moderation_and_pagination(db):
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()
    post = create_community_post(
        CommunityPostCreate(
            category="flood_update",
            title="Elderly trapped near Velachery bypass",
            content="Water rising fast, urgent rescue needed",
            zone="Velachery",
        ),
        current_user=citizen,
        db=db,
    )
    assert post["verification_status"] == "pending"
    assert post["urgency_score"] == 5

    # Duplicate detection
    dup = create_community_post(
        CommunityPostCreate(
            category="flood_update",
            title="Elderly trapped near Velachery bypass",
            content="Water rising fast, urgent rescue needed",
            zone="Velachery",
        ),
        current_user=citizen,
        db=db,
    )
    assert dup["is_duplicate"] is True

    page = list_feed_posts(limit=2, offset=0, db=db)
    assert len(page) == 2
    alerts_page = list_alerts(limit=2, offset=0, db=db)
    assert len(alerts_page) == 2


def test_saferoute_never_marks_unknown_safe(db):
    route = recommend_route(origin="Saidapet", destination="Guindy Hub", verified_only=False, db=db)
    assert route["found"] is True
    assert route["route_safety"] == "CONTAINS_UNKNOWN_SEGMENTS"

    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()
    unknown_road = db.query(RoadSegment).filter(RoadSegment.safety_status == "UNKNOWN").first()
    rep = report_road_condition(
        RoadReportRequest(road_id=unknown_road.id, condition="clear"),
        current_user=citizen,
        db=db,
    )
    assert rep["safety_status"] == "UNKNOWN"


def test_supply_duplicate_order_prevention_and_delivery(db):
    supplier_user = db.query(User).filter(User.email == "supplier@demo.in").first()
    responder = db.query(User).filter(User.email == "responder@demo.in").first()
    delivery_user = db.query(User).filter(User.email == "delivery@demo.in").first()
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()

    item = db.query(InventoryItem).first()
    updated = update_inventory_stock(item.id, InventoryUpdate(quantity_available=item.quantity_available + 20), current_user=supplier_user, db=db)
    assert updated["quantity_available"] >= 20

    hr = submit_help_request(
        HelpRequestCreate(category="Food and drinking water", description="Need water bottles urgently", people_count=4, zone="Velachery"),
        current_user=citizen,
        db=db,
    )

    prop = propose_delivery_order(
        OrderProposeRequest(
            help_request_id=hr["id"],
            supplier_id=item.supplier_id,
            inventory_item_id=item.id,
            quantity=10,
            destination_zone="Velachery",
        ),
        current_user=responder,
        db=db,
    )

    # Duplicate order for same help request must fail with 409
    with pytest.raises(HTTPException) as dup_exc:
        propose_delivery_order(
            OrderProposeRequest(
                help_request_id=hr["id"],
                supplier_id=item.supplier_id,
                inventory_item_id=item.id,
                quantity=5,
                destination_zone="Velachery",
            ),
            current_user=responder,
            db=db,
        )
    assert dup_exc.value.status_code == 409

    # Approve and complete delivery
    decide_approval(prop["approval_id"], ApprovalDecision(decision="approved"), current_user=responder, db=db)
    gps = simulate_gps_tick(current_user=delivery_user, db=db)
    assert gps["data_source"] == "SIMULATED DEMO DATA"

    done = update_order_status(prop["order_id"], DeliveryStatusUpdate(status="delivered"), current_user=delivery_user, db=db)
    assert done["status"] == "delivered"
    refreshed_hr = db.query(HelpRequest).filter(HelpRequest.id == hr["id"]).first()
    assert refreshed_hr.status == "fulfilled"


def test_multi_agent_orchestrator_and_hitl_approval(db):
    run_data = run_multi_agent_cycle(db, region="Chennai")
    assert len(run_data["step_logs"]) == 11  # 10 agents + Central Orchestrator

    responder = db.query(User).filter(User.email == "responder@demo.in").first()
    approvals = list_approvals(status="pending", limit=50, offset=0, current_user=responder, db=db)
    assert len(approvals) >= 1

    decision = decide_approval(
        approvals[0]["id"],
        ApprovalDecision(decision="approved"),
        current_user=responder,
        db=db,
    )
    assert decision["status"] == "approved"


def test_rate_limiter_blocks_burst():
    clear_rate_limits()
    limiter = rate_limit("test_bucket", max_requests=2, window_seconds=60)
    fake_req = Request({"type": "http", "client": ("127.0.0.1", 12345), "headers": []})
    limiter(fake_req)
    limiter(fake_req)
    with pytest.raises(HTTPException) as exc:
        limiter(fake_req)
    assert exc.value.status_code == 429


def test_authority_road_verification_and_moderation(db):
    authority = db.query(User).filter(User.email == "authority@demo.in").first()
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()

    # Fake news rumor flagged automatically
    rumor = create_community_post(
        CommunityPostCreate(
            category="flood_update",
            title="Forward to 10 groups",
            content="Please forward to 10 groups immediately",
            zone="Adyar",
        ),
        current_user=citizen,
        db=db,
    )
    assert rumor["verification_status"] == "disputed"

    # Authority verifies legitimate community post
    legit = create_community_post(
        CommunityPostCreate(
            category="flood_update",
            title="Adyar bridge clear",
            content="Water receded at Adyar bridge",
            zone="Adyar",
        ),
        current_user=citizen,
        db=db,
    )
    moderated = moderate_post(
        legit["id"],
        ModerationDecision(verification_status="verified", notes="Confirmed by patrol"),
        current_user=authority,
        db=db,
    )
    assert moderated["verification_status"] == "verified"

    # Authority verifies UNKNOWN road as CONFIRMED_SAFE
    unknown_road = db.query(RoadSegment).filter(RoadSegment.safety_status == "UNKNOWN").first()
    verified_road = verify_road_status(
        unknown_road.id,
        RoadVerifyRequest(safety_status="CONFIRMED_SAFE"),
        current_user=authority,
        db=db,
    )
    assert verified_road["safety_status"] == "CONFIRMED_SAFE"


def test_assistance_responder_flow_and_supply_shortages(db):
    responder = db.query(User).filter(User.email == "responder@demo.in").first()
    supplier_user = db.query(User).filter(User.email == "supplier@demo.in").first()
    authority = db.query(User).filter(User.email == "authority@demo.in").first()
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()

    hr = submit_help_request(
        HelpRequestCreate(category="Rescue assistance", description="Family stranded on roof", people_count=4, zone="Velachery"),
        current_user=citizen,
        db=db,
    )
    assert hr["urgency"] == "critical"

    updated_hr = update_help_request(
        hr["id"],
        HelpStatusUpdate(status="in_progress"),
        current_user=responder,
        db=db,
    )
    assert updated_hr["status"] == "in_progress"

    supplier = db.query(Supplier).first()
    added = add_inventory_item(
        InventoryCreate(
            supplier_id=supplier.id,
            item_name="Solar Emergency Lanterns",
            category="emergency_kit",
            quantity_available=10,
            unit="units",
            reorder_threshold=25,
        ),
        current_user=supplier_user,
        db=db,
    )
    assert added["quantity_available"] == 10

    shortages = list_inventory(shortage_only=True, db=db)
    assert any(i["item_name"] == "Solar Emergency Lanterns" for i in shortages)

    logs = list_audit_logs(limit=10, offset=0, current_user=authority, db=db)
    assert len(logs) >= 1
