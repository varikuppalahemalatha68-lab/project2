"""Phase 9: Multi-Agent Orchestrator & Chennai Demo Trigger Endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_multi_agent_cycle
from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.core.security import ROLE_AUTHORITY, ROLE_RESPONDER, require_roles
from app.models.db_models import AgentRunLog, User

router = APIRouter(prefix="/api/v1/agents", tags=["Multi-Agent Orchestrator"])


@router.post("/run-cycle", dependencies=[Depends(rate_limit("agent_cycle", 5, 60))])
def trigger_orchestrator(
    region: str = Query(default="Chennai", min_length=2, max_length=120),
    current_user: User = Depends(require_roles([ROLE_RESPONDER, ROLE_AUTHORITY])),
    db: Session = Depends(get_db),
):
    """Execute the full 10-agent + Central Orchestrator LangGraph workflow."""
    result = run_multi_agent_cycle(db, region=region.strip())
    record_audit_log(
        db, current_user.id, current_user.role, "AGENT_CYCLE_EXECUTED",
        "agent_run", result["run_id"], f"Executed 10-agent cycle for {region}",
    )
    return result


@router.get("/logs")
def get_recent_agent_logs(
    limit: int = Query(default=33, ge=1, le=200),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AgentRunLog)
        .order_by(AgentRunLog.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": l.id,
            "run_id": l.run_id,
            "agent_name": l.agent_name,
            "step_order": l.step_order,
            "status": l.status,
            "summary": l.summary,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in reversed(logs)
    ]
