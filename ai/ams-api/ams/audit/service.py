from typing import Any

from pydantic_core import to_jsonable_python
from sqlalchemy.orm import Session

from ams.audit.models import AuditLog
from ams.database import Base

# Names for actors that are not people.
SYSTEM = "system"
ALERTMANAGER = "alertmanager"
AI = "ai"


def audit(session: Session, actor: str, action: str, entity: Base, details: dict[str, Any] | None = None) -> None:
    """Part of the current transaction: the change and its record are saved together or not at all."""
    session.add(AuditLog(actor=actor, action=action, entity_id=entity.id, details=to_jsonable_python(details or {})))
