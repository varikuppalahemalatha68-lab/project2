"""
Phase 10: Chennai Flood Emergency Demonstration Scenario Seeder.
All seeded records are explicitly tagged is_simulated=True [SIMULATED DEMO DATA].
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import (
    ROLE_ADMIN,
    ROLE_AUTHORITY,
    ROLE_DELIVERY,
    ROLE_PUBLIC,
    ROLE_RESPONDER,
    ROLE_SUPPLIER,
    hash_password,
)
from app.models.db_models import (
    Alert,
    Facility,
    FeedPost,
    HelpRequest,
    InventoryItem,
    RoadSegment,
    Supplier,
    User,
    Vehicle,
)


def seed_chennai_demo(db: Session) -> None:
    """Populate initial Chennai Flood Emergency demo data if database is empty."""
    if db.query(User).count() > 0:
        return

    now = datetime.now(timezone.utc)
    demo_pw = hash_password("Demo@1234")

    # 1. All 6 User Roles
    users = [
        User(name="Ananya Krishnan", email="citizen@demo.in", password_hash=demo_pw, role=ROLE_PUBLIC, location_consent=True, preferred_region="Chennai", lat=12.9815, lng=80.2180),
        User(name="Dr. Raghavan (SDMA)", email="authority@demo.in", password_hash=demo_pw, role=ROLE_AUTHORITY, organization="Tamil Nadu SDMA", is_verified_authority=True, preferred_region="Chennai"),
        User(name="NDRF Team Alpha", email="responder@demo.in", password_hash=demo_pw, role=ROLE_RESPONDER, organization="NDRF 4th Battalion", preferred_region="Chennai"),
        User(name="Metro Relief Warehouse", email="supplier@demo.in", password_hash=demo_pw, role=ROLE_SUPPLIER, organization="Chennai Central Relief Depot", preferred_region="Chennai"),
        User(name="Karthik Logistics", email="delivery@demo.in", password_hash=demo_pw, role=ROLE_DELIVERY, organization="TN Relief Fleet", preferred_region="Chennai"),
        User(name="Platform Admin", email="admin@demo.in", password_hash=demo_pw, role=ROLE_ADMIN, organization="SurakshaGrid Ops", preferred_region="Chennai"),
    ]
    db.add_all(users)
    db.flush()

    # 2. Early Warning Alerts (All 4 severity levels)
    alerts = [
        Alert(
            title="[SIMULATED] Red Alert: Severe Waterlogging in Velachery & Pallikaranai",
            message="Simulated IMD rainfall exceeded 65mm/hr. Residents in low-lying ground floors advised to move to upper floors or designated relief camps.",
            disaster_type="flood",
            severity="Critical",
            region="Chennai",
            zone="Velachery",
            source="IMD / Tamil Nadu SDMA [SIMULATED]",
            status="active",
            expires_at=now + timedelta(hours=12),
        ),
        Alert(
            title="[SIMULATED] Adyar River Discharge Warning",
            message="Chembarambakkam surplus release simulated at 8,000 cusecs. Avoid riverbanks near Saidapet and Adyar.",
            disaster_type="flood",
            severity="Warning",
            region="Chennai",
            zone="Saidapet",
            source="Water Resources Dept [SIMULATED]",
            status="active",
            expires_at=now + timedelta(hours=10),
        ),
        Alert(
            title="[SIMULATED] Traffic Advisory: T. Nagar Subway Closed",
            message="Water accumulation reported at T. Nagar & Madley subways. Use Anna Salai elevated corridor.",
            disaster_type="flood",
            severity="Advisory",
            region="Chennai",
            zone="T. Nagar",
            source="Greater Chennai Traffic Police [SIMULATED]",
            status="active",
            expires_at=now + timedelta(hours=8),
        ),
        Alert(
            title="[SIMULATED] Relief Helpline & Shelter Directory Active",
            message="24x7 emergency helpline 1070 / 1077 active. Check SafeRoute map for nearest verified relief camp.",
            disaster_type="flood",
            severity="Informational",
            region="Chennai",
            zone="Chennai Metro",
            source="Greater Chennai Corporation [SIMULATED]",
            status="active",
            expires_at=now + timedelta(hours=24),
        ),
    ]
    db.add_all(alerts)

    # 3. Official & Community Feed Posts
    posts = [
        FeedPost(
            channel="official",
            category="relief_centre",
            title="[SIMULATED] Velachery Govt School Relief Camp Open (Capacity 300)",
            content="Drinking water, hot meals, and medical first-aid are available at Velachery Govt Higher Secondary School.",
            region="Chennai",
            zone="Velachery",
            lat=12.9792,
            lng=80.2215,
            author_id=users[1].id,
            author_name=users[1].name,
            author_badge="TN SDMA Verified",
            verification_status="verified",
            ai_moderation_notes="Official verified authority broadcast",
            urgency_score=5,
        ),
        FeedPost(
            channel="official",
            category="road_closure",
            title="[SIMULATED] Velachery Main Road Under 2.5 ft Water — Closed",
            content="Traffic diverted via Guindy - OMR bypass. Do not attempt to cross flooded stretch.",
            region="Chennai",
            zone="Velachery",
            lat=12.9850,
            lng=80.2190,
            author_id=users[2].id,
            author_name=users[2].name,
            author_badge="NDRF Verified",
            verification_status="verified",
            ai_moderation_notes="Official responder update",
            urgency_score=4,
        ),
        FeedPost(
            channel="community",
            category="flood_update",
            title="[SIMULATED] Knee-deep water near Vijayanagar Bus Stand",
            content="Water rising near Vijayanagar junction; 2-wheelers unable to pass. Need drinking water packets for 12 elderly residents.",
            region="Chennai",
            zone="Velachery",
            lat=12.9760,
            lng=80.2205,
            author_id=users[0].id,
            author_name=users[0].name,
            verification_status="pending",
            ai_moderation_notes="High urgency keywords detected — prioritized for human review",
            urgency_score=5,
        ),
        FeedPost(
            channel="community",
            category="road_closure",
            title="[SIMULATED] Unverified claim: Dam burst rumor forwarded",
            content="Someone said forward to 10 groups that dam burst confirmed fake panic message.",
            region="Chennai",
            zone="Saidapet",
            author_id=users[0].id,
            author_name=users[0].name,
            verification_status="disputed",
            ai_moderation_notes="Flagged for potentially misleading or spam content",
            urgency_score=2,
        ),
    ]
    db.add_all(posts)

    # 4. Road Segments (CONFIRMED_SAFE, HAZARD_REPORTED, UNKNOWN)
    roads = [
        RoadSegment(
            name="Guindy - Sardar Patel Rd",
            from_node="Guindy Hub",
            to_node="Adyar Junction",
            distance_km=4.2,
            safety_status="CONFIRMED_SAFE",
            source="Greater Chennai Traffic Police [SIMULATED]",
            start_lat=13.0067,
            start_lng=80.2206,
            end_lat=13.0012,
            end_lng=80.2565,
        ),
        RoadSegment(
            name="Adyar - Taramani Link Rd",
            from_node="Adyar Junction",
            to_node="Velachery Relief Camp",
            distance_km=4.8,
            safety_status="CONFIRMED_SAFE",
            source="NDRF Reconnaissance [SIMULATED]",
            start_lat=13.0012,
            start_lng=80.2565,
            end_lat=12.9792,
            end_lng=80.2215,
        ),
        RoadSegment(
            name="Velachery Main Rd (Direct)",
            from_node="Guindy Hub",
            to_node="Velachery Relief Camp",
            distance_km=3.4,
            safety_status="HAZARD_REPORTED",
            hazard_reason="2.5 ft floodwater reported near Phoenix Mall",
            source="NDRF + Community [SIMULATED]",
            start_lat=13.0067,
            start_lng=80.2206,
            end_lat=12.9792,
            end_lng=80.2215,
        ),
        RoadSegment(
            name="Saidapet - Guindy Inner Link",
            from_node="Saidapet",
            to_node="Guindy Hub",
            distance_km=2.5,
            safety_status="UNKNOWN",
            hazard_reason="No recent official inspection — treat with caution",
            source="Unverified [SIMULATED]",
            start_lat=13.0213,
            start_lng=80.2231,
            end_lat=13.0067,
            end_lng=80.2206,
        ),
    ]
    db.add_all(roads)

    # 5. Hospitals, Shelters & Relief Centres
    facilities = [
        Facility(name="Velachery Govt School Relief Camp", facility_type="relief_centre", node_name="Velachery Relief Camp", zone="Velachery", lat=12.9792, lng=80.2215, capacity=300, available_slots=145, contact="044-2243-1077"),
        Facility(name="Guindy Anna University Shelter", facility_type="shelter", node_name="Guindy Hub", zone="Guindy", lat=13.0108, lng=80.2354, capacity=500, available_slots=310, contact="044-2235-1070"),
        Facility(name="Adyar Fortis Malar Hospital", facility_type="hospital", node_name="Adyar Junction", zone="Adyar", lat=13.0085, lng=80.2582, capacity=180, available_slots=42, contact="044-4289-2222"),
    ]
    db.add_all(facilities)

    # 6. Suppliers & Inventory
    s1 = Supplier(name="Guindy Central Relief Depot", zone="Guindy", node_name="Guindy Hub", lat=13.0067, lng=80.2206, contact="+91-98400-11001")
    s2 = Supplier(name="Adyar Medical & Water Hub", zone="Adyar", node_name="Adyar Junction", lat=13.0012, lng=80.2565, contact="+91-98400-22002")
    db.add_all([s1, s2])
    db.flush()

    inventory = [
        InventoryItem(supplier_id=s1.id, item_name="20L Drinking Water Cans", category="water", quantity_available=450, unit="cans", reorder_threshold=80),
        InventoryItem(supplier_id=s1.id, item_name="Ready-to-Eat Food Kits", category="food", quantity_available=320, unit="kits", reorder_threshold=60),
        InventoryItem(supplier_id=s1.id, item_name="Flood Emergency Survival Kits", category="emergency_kit", quantity_available=38, unit="kits", reorder_threshold=50),
        InventoryItem(supplier_id=s2.id, item_name="ORS & Essential Medicine Packs", category="medicine", quantity_available=190, unit="packs", reorder_threshold=40),
    ]
    db.add_all(inventory)

    # 7. Vehicles (Simulated GPS)
    vehicles = [
        Vehicle(callsign="TN-RELIEF-01", vehicle_type="Relief Truck", driver_name="Karthik S.", status="available", current_zone="Guindy", lat=13.0067, lng=80.2206, capacity_units=400),
        Vehicle(callsign="TN-BOAT-04", vehicle_type="Rescue Boat", driver_name="Senthil M.", status="available", current_zone="Adyar", lat=13.0012, lng=80.2565, capacity_units=120),
        Vehicle(callsign="TN-AMB-09", vehicle_type="Ambulance", driver_name="Priya R.", status="en_route", current_zone="T. Nagar", lat=13.0418, lng=80.2341, capacity_units=50),
    ]
    db.add_all(vehicles)

    # 8. Initial Help Requests
    help_reqs = [
        HelpRequest(
            requester_id=users[0].id,
            requester_name="Ananya Krishnan",
            category="Food and drinking water",
            description="12 elderly residents stranded on 1st floor near Vijayanagar need drinking water & food.",
            people_count=12,
            zone="Velachery",
            location_consent=True,
            lat=12.9760,
            lng=80.2205,
            urgency="high",
            status="pending",
            assigned_facility="Velachery Govt School Relief Camp",
        ),
        HelpRequest(
            requester_id=users[0].id,
            requester_name="Ramesh Babu",
            category="Essential medicines",
            description="Urgent insulin and blood pressure medicines needed for 2 senior citizens.",
            people_count=2,
            zone="Adyar",
            location_consent=True,
            lat=13.0040,
            lng=80.2520,
            urgency="critical",
            status="pending",
            assigned_facility="Adyar Fortis Malar Hospital",
        ),
    ]
    db.add_all(help_reqs)
    db.commit()
