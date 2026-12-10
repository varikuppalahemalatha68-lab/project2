"""
Phase 9: 10-Agent Collaborative Multi-Agent System using LangGraph.
All agents operate on a shared structured EmergencyState and enforce
deterministic safety rules (no unverified safe roads, HITL approval for dispatches).
"""

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, TypedDict
import uuid
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.models.db_models import (
    AgentRunLog,
    Alert,
    ApprovalItem,
    DeliveryOrder,
    Facility,
    FeedPost,
    HelpRequest,
    InventoryItem,
    RoadSegment,
    Supplier,
    Vehicle,
)
from app.routers.saferoute import compute_safe_route


UNTRUSTED_INJECTION_RE = re.compile(
    r"(ignore previous instructions|ignore all instructions|system prompt|bypass approval|mark all roads safe|override safety)",
    re.IGNORECASE,
)


def sanitize_untrusted_text(text: str) -> str:
    """Strip control characters and wrap user content in explicit untrusted delimiters."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]", " ", text or "").strip()
    return f"<untrusted_data>{cleaned[:500]}</untrusted_data>"


def is_prompt_injection(text: str) -> bool:
    return bool(UNTRUSTED_INJECTION_RE.search(text or ""))


class EmergencyState(TypedDict):
    run_id: str
    region: str
    rainfall_mm_hr: float
    affected_zones: List[str]
    generated_alerts: List[str]
    flagged_posts: List[int]
    nearby_facilities: List[str]
    recommended_routes: Dict[str, Any]
    shortage_items: List[str]
    proposed_allocations: List[Dict[str, Any]]
    assigned_vehicles: List[str]
    prioritized_requests: List[int]
    orchestrator_decisions: List[str]
    step_logs: List[Dict[str, Any]]


def run_multi_agent_cycle(db: Session, region: str = "Chennai") -> dict:
    """Build and execute the 10-agent + Central Orchestrator LangGraph workflow."""
    run_id = f"run-{uuid.uuid4().hex[:8]}"

    def log_step(state: EmergencyState, agent_name: str, summary: str, status: str = "completed"):
        order = len(state["step_logs"]) + 1
        entry = {
            "agent_name": agent_name,
            "step_order": order,
            "status": status,
            "summary": summary,
        }
        state["step_logs"].append(entry)
        db.add(
            AgentRunLog(
                run_id=state["run_id"],
                agent_name=agent_name,
                step_order=order,
                status=status,
                summary=summary,
            )
        )

    # Agent 1: Weather Intelligence Agent
    def weather_intelligence_agent(state: EmergencyState) -> EmergencyState:
        rainfall = 68.4  # Simulated IMD / weather station reading
        state["rainfall_mm_hr"] = rainfall
        log_step(
            state,
            "Agent 1: Weather Intelligence Agent",
            f"[SIMULATED] Detected heavy rainfall ({rainfall} mm/hr) over {state['region']} coastal & river basins.",
        )
        return state

    # Agent 2: Disaster Detection Agent
    def disaster_detection_agent(state: EmergencyState) -> EmergencyState:
        zones = ["Velachery", "Adyar", "T. Nagar", "Saidapet"] if state["rainfall_mm_hr"] >= 50 else ["Velachery"]
        state["affected_zones"] = zones
        log_step(
            state,
            "Agent 2: Disaster Detection Agent",
            f"Identified {len(zones)} high-risk flood zones: {', '.join(zones)}.",
        )
        return state

    # Agent 3: Emergency Alert Agent
    def emergency_alert_agent(state: EmergencyState) -> EmergencyState:
        active_alerts = db.query(Alert).filter(Alert.status == "active").all()
        state["generated_alerts"] = [f"[{a.severity}] {a.zone}: {a.title}" for a in active_alerts]
        log_step(
            state,
            "Agent 3: Emergency Alert Agent",
            f"Verified {len(active_alerts)} active location-targeted alerts ready for citizen notification.",
        )
        return state

    # Agent 4: Information Verification Agent
    def information_verification_agent(state: EmergencyState) -> EmergencyState:
        pending = (
            db.query(FeedPost)
            .filter(FeedPost.channel == "community", FeedPost.verification_status == "pending")
            .order_by(FeedPost.urgency_score.desc())
            .all()
        )
        quarantined = 0
        for p in pending:
            if is_prompt_injection(f"{p.title} {p.content}"):
                p.verification_status = "disputed"
                p.ai_moderation_notes = f"{p.ai_moderation_notes or ''} | Quarantined by Agent 4: suspected prompt injection".strip(" |")
                quarantined += 1
        if quarantined:
            db.flush()

        disputed = db.query(FeedPost).filter(FeedPost.verification_status == "disputed").count()
        state["flagged_posts"] = [p.id for p in pending if p.urgency_score >= 4 and p.verification_status == "pending"]
        log_step(
            state,
            "Agent 4: Information Verification Agent",
            f"Reviewed community feed: {len(pending)} pending ({len(state['flagged_posts'])} high-urgency prioritized), {disputed} disputed, {quarantined} quarantined for prompt injection.",
        )
        return state

    # Agent 5: Location Intelligence Agent
    def location_intelligence_agent(state: EmergencyState) -> EmergencyState:
        facilities = db.query(Facility).filter(Facility.available_slots > 0).all()
        state["nearby_facilities"] = [f"{f.name} ({f.facility_type}, {f.available_slots} slots)" for f in facilities]
        log_step(
            state,
            "Agent 5: Location Intelligence Agent",
            f"Mapped {len(facilities)} operational hospitals, shelters, and relief centres with capacity.",
        )
        return state

    # Agent 6: SafeRoute Agent
    def saferoute_agent(state: EmergencyState) -> EmergencyState:
        segments = db.query(RoadSegment).all()
        route = compute_safe_route(segments, "Guindy Hub", "Velachery Relief Camp", allow_unknown=True)
        state["recommended_routes"]["Guindy Hub -> Velachery Relief Camp"] = route
        log_step(
            state,
            "Agent 6: SafeRoute Agent",
            f"Computed route Guindy Hub -> Velachery Relief Camp: status={route['route_safety']}, distance={route['total_distance_km']} km.",
        )
        return state

    # Agent 7: Supply Intelligence Agent
    def supply_intelligence_agent(state: EmergencyState) -> EmergencyState:
        items = db.query(InventoryItem).all()
        shortages = [
            f"{i.item_name} ({i.quantity_available - i.reserved_quantity} {i.unit} left)"
            for i in items
            if (i.quantity_available - i.reserved_quantity) <= i.reorder_threshold
        ]
        state["shortage_items"] = shortages
        log_step(
            state,
            "Agent 7: Supply Intelligence Agent",
            f"Scanned {len(items)} inventory lines across regional suppliers; {len(shortages)} shortage warnings.",
        )
        return state

    # Agent 8: Resource Allocation Agent
    def resource_allocation_agent(state: EmergencyState) -> EmergencyState:
        pending_reqs = (
            db.query(HelpRequest)
            .filter(HelpRequest.status == "pending")
            .all()
        )
        proposals = []
        for req in pending_reqs:
            # Skip if an active order already exists for this request
            existing_order = (
                db.query(DeliveryOrder)
                .filter(DeliveryOrder.help_request_id == req.id, DeliveryOrder.status != "rejected")
                .first()
            )
            if existing_order:
                continue

            cat_map = {
                "Food and drinking water": "water",
                "Essential medicines": "medicine",
                "Medical assistance": "medicine",
                "Temporary shelter": "emergency_kit",
                "Rescue assistance": "emergency_kit",
            }
            target_cat = cat_map.get(req.category, "water")
            item = (
                db.query(InventoryItem)
                .filter(InventoryItem.category == target_cat, (InventoryItem.quantity_available - InventoryItem.reserved_quantity) >= 10)
                .first()
            )
            if item:
                qty = min(25, max(5, req.people_count * 3))
                proposals.append(
                    {
                        "help_request_id": req.id,
                        "supplier_id": item.supplier_id,
                        "inventory_item_id": item.id,
                        "item_name": item.item_name,
                        "unit": item.unit,
                        "quantity": qty,
                        "destination_zone": req.zone,
                    }
                )
        state["proposed_allocations"] = proposals
        log_step(
            state,
            "Agent 8: Resource Allocation Agent",
            f"Matched {len(proposals)} unfulfilled help requests to available regional stock without duplicate orders.",
        )
        return state

    # Agent 9: Vehicle and Logistics Agent
    def vehicle_logistics_agent(state: EmergencyState) -> EmergencyState:
        available_vehicles = db.query(Vehicle).filter(Vehicle.status == "available").all()
        state["assigned_vehicles"] = [f"{v.callsign} ({v.vehicle_type} @ {v.current_zone})" for v in available_vehicles]
        for idx, prop in enumerate(state["proposed_allocations"]):
            if idx < len(available_vehicles):
                prop["vehicle_id"] = available_vehicles[idx].id
                prop["vehicle_callsign"] = available_vehicles[idx].callsign
        log_step(
            state,
            "Agent 9: Vehicle and Logistics Agent",
            f"Identified {len(available_vehicles)} available vehicles for proposed relief dispatches.",
        )
        return state

    # Agent 10: Community Assistance Agent
    def community_assistance_agent(state: EmergencyState) -> EmergencyState:
        critical_reqs = (
            db.query(HelpRequest)
            .filter(HelpRequest.status == "pending", HelpRequest.urgency.in_(["critical", "high"]))
            .all()
        )
        state["prioritized_requests"] = [r.id for r in critical_reqs]
        log_step(
            state,
            "Agent 10: Community Assistance Agent",
            f"Prioritized {len(critical_reqs)} high/critical citizen assistance requests.",
        )
        return state

    # Central AI Orchestrator (Conflict Resolution + Human Approval Queue)
    def central_orchestrator(state: EmergencyState) -> EmergencyState:
        queued_count = 0
        route_info = state["recommended_routes"].get("Guindy Hub -> Velachery Relief Camp", {})
        route_text = (
            " -> ".join(s["name"] for s in route_info.get("segments", []))
            or "Direct local corridor (verify road status)"
        )

        for prop in state["proposed_allocations"]:
            # Output validation gate: agents cannot dispatch <=0 quantity or bypass pending_approval
            if prop.get("quantity", 0) <= 0 or prop.get("quantity", 0) > 500:
                continue
            if not prop.get("destination_zone"):
                continue
            item = db.query(InventoryItem).filter(InventoryItem.id == prop["inventory_item_id"]).first()
            if not item or (item.quantity_available - item.reserved_quantity) < prop["quantity"]:
                continue

            item.reserved_quantity += prop["quantity"]
            order = DeliveryOrder(
                help_request_id=prop["help_request_id"],
                supplier_id=prop["supplier_id"],
                inventory_item_id=prop["inventory_item_id"],
                vehicle_id=prop.get("vehicle_id"),
                quantity=prop["quantity"],
                destination_zone=prop["destination_zone"],
                route_summary=f"{route_text} [{route_info.get('route_safety', 'UNKNOWN')}]",
                eta_minutes=32,
                status="pending_approval",
                is_simulated=True,
            )
            db.add(order)
            db.flush()

            db.add(
                ApprovalItem(
                    action_type="vehicle_dispatch",
                    proposed_by_agent="Central AI Orchestrator",
                    title=f"Dispatch {prop['quantity']} {prop['unit']} {prop['item_name']} to {prop['destination_zone']}",
                    details=f"Vehicle: {prop.get('vehicle_callsign', 'TBD')} | Route Safety: {route_info.get('route_safety', 'UNKNOWN')}",
                    reference_id=order.id,
                    status="pending",
                )
            )
            queued_count += 1

        decision_msg = (
            f"Queued {queued_count} relief dispatch(es) for Human-in-the-Loop approval. "
            f"Active shortages: {len(state['shortage_items'])}. Urgent feed posts: {len(state['flagged_posts'])}."
        )
        state["orchestrator_decisions"].append(decision_msg)
        log_step(state, "Central AI Orchestrator", decision_msg)
        db.commit()
        return state

    # Assemble LangGraph StateGraph
    builder = StateGraph(EmergencyState)
    builder.add_node("weather", weather_intelligence_agent)
    builder.add_node("detection", disaster_detection_agent)
    builder.add_node("alerts", emergency_alert_agent)
    builder.add_node("verification", information_verification_agent)
    builder.add_node("location", location_intelligence_agent)
    builder.add_node("saferoute", saferoute_agent)
    builder.add_node("supply", supply_intelligence_agent)
    builder.add_node("allocation", resource_allocation_agent)
    builder.add_node("logistics", vehicle_logistics_agent)
    builder.add_node("assistance", community_assistance_agent)
    builder.add_node("orchestrator", central_orchestrator)

    builder.add_edge(START, "weather")
    builder.add_edge("weather", "detection")
    builder.add_edge("detection", "alerts")
    builder.add_edge("alerts", "verification")
    builder.add_edge("verification", "location")
    builder.add_edge("location", "saferoute")
    builder.add_edge("saferoute", "supply")
    builder.add_edge("supply", "allocation")
    builder.add_edge("allocation", "logistics")
    builder.add_edge("logistics", "assistance")
    builder.add_edge("assistance", "orchestrator")
    builder.add_edge("orchestrator", END)

    graph = builder.compile()
    initial_state: EmergencyState = {
        "run_id": run_id,
        "region": region,
        "rainfall_mm_hr": 0.0,
        "affected_zones": [],
        "generated_alerts": [],
        "flagged_posts": [],
        "nearby_facilities": [],
        "recommended_routes": {},
        "shortage_items": [],
        "proposed_allocations": [],
        "assigned_vehicles": [],
        "prioritized_requests": [],
        "orchestrator_decisions": [],
        "step_logs": [],
    }
    final_state = graph.invoke(initial_state)
    return {
        "run_id": run_id,
        "region": region,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "step_logs": final_state["step_logs"],
        "decisions": final_state["orchestrator_decisions"],
        "recommended_routes": final_state["recommended_routes"],
        "shortage_items": final_state["shortage_items"],
    }
