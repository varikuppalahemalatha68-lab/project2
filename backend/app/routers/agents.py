"""Phase 9: Multi-Agent Orchestrator & Chennai Demo Trigger Endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_multi_agent_cycle
from app.core.database import get_db
from app.models.db_models import AgentRunLog

router = APIRouter(prefix="/api/v1/agents", tags=["Multi-Agent Orchestrator"])


@router.post("/run-cycle")
def trigger_orchestrator(region: str = "Chennai", db: Session = Depends(get_db)):
    """Execute the full 10-agent + Central Orchestrator LangGraph workflow."""
    return run_multi_agent_cycle(db, region=region)


@router.get("/logs")
def get_recent_agent_logs(limit: int = 33, db: Session = Depends(get_db)):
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
