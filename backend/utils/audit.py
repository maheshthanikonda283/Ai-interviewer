"""Audit logging helper for security-sensitive operations."""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from models.entities import AuditLog


def log_audit_event(
    db: Session,
    action: str,
    user_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: str = "",
):
    entry = AuditLog(
        user_id=user_id,
        action=action,
        details=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
