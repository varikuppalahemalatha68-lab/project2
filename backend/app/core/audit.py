"""Audit logging helper for critical emergency, moderation, and dispatch decisions."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from app.models.db_models import AuditLog


def record_audit_log(
    db: Session,
    actor_id: Optional[int],
    actor_role: str,
    action: str,
    target_type: str,
    target_id: str,
    details: str,
) -> AuditLog:
    """Persist an immutable audit log entry for traceability and trust."""
    entry = AuditLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        details=details,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
