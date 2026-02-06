from sqlalchemy.orm import Session
from models import AuditLog
from typing import Optional, Any
from datetime import datetime
import json
import hashlib


class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles datetime objects."""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def create_audit_log(
    db: Session,
    actor_id: int,
    action: str,
    entity_type: str,
    entity_id: str,
    details: Optional[dict] = None
) -> AuditLog:
    """
    Creates an immutable audit log entry.
    """
    
    # Calculate hash of the details to verify integrity later
    details_str = json.dumps(details, sort_keys=True, cls=DateTimeEncoder) if details else ""
    details_hash = hashlib.sha256(details_str.encode()).hexdigest()
    # Serialize details to handle datetime objects in JSON column
    serialized_details = json.loads(details_str) if details else None
    
    log_entry = AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=serialized_details,
        details_hash=details_hash
    )
    
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry
