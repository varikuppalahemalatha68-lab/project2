"""End-to-end automated tests covering Phases 1-10 (synchronous, zero-socket)."""

import os
import tempfile
import pytest
from fastapi import HTTPException

# Use an isolated temporary SQLite DB for tests
tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.name}"

from app.agents.orchestrator import run_multi_agent_cycle  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import ROLE_AUTHORITY, ROLE_PUBLIC, ROLE_RESPONDER, require_roles  # noqa: E402
from app.main import get_dashboard_summary, health_check  # noqa: E402
from app.models.db_models import RoadSegment, User  # noqa: E402
from app.routers.alerts import AlertCreate, create_alert  # noqa: E402
from app.routers.feed import CommunityPostCreate, create_community_post  # noqa: E402
from app.routers.logistics import ApprovalDecision, decide_approval, list_approvals  # noqa: E402
from app.routers.saferoute import RoadReportRequest, recommend_route, report_road_condition  # noqa: E402
from app.seed_demo import seed_chennai_demo  # noqa: E402


@pytest.fixture(scope="module")
def db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_chennai_demo(session)
    yield session
    session.close()


def test_health_and_summary(db):
    h = health_check()
    assert h["status"] == "ok"

    summary = get_dashboard_summary(db=db)
    assert summary["data_source"] == "SIMULATED DEMO DATA"
    assert summary["region"] == "Chennai, Tamil Nadu, India"


def test_rbac_enforcement(db):
    citizen = db.query(User).filter(User.email == "citizen@demo.in").first()
    authority = db.query(User).filter(User.email == "authority@demo.in").first()

    checker = require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])
    with pytest.raises(HTTPException) as exc:
        checker(current_user=citizen)
    assert exc.value.status_code == 403

    assert checker(current_user=authority).role == ROLE_AUTHORITY

    created = create_alert(
        AlertCreate(title="Official Test", message="Test", zone="Velachery", severity="Warning"),
        current_user=authority,
        db=db,
    )
    assert created["status"] == "created"


def test_community_feed_moderation(db):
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


def test_multi_agent_orchestrator_and_hitl_approval(db):
    run_data = run_multi_agent_cycle(db, region="Chennai")
    assert len(run_data["step_logs"]) == 11  # 10 agents + Central Orchestrator

    approvals = list_approvals(status="pending", db=db)
    assert len(approvals) >= 1

    responder = db.query(User).filter(User.email == "responder@demo.in").first()
    decision = decide_approval(
        approvals[0]["id"],
        ApprovalDecision(decision="approved"),
        current_user=responder,
        db=db,
    )
    assert decision["status"] == "approved"
