from pydantic_core import to_jsonable_python
from sqlalchemy.orm import Session

from ams.audit.models import AuditLog
from ams.events import Event, subscribe


@subscribe
def write_audit_log(session: Session, event: Event) -> None:
    """Every event is recorded, so a new kind of event can never be forgotten here."""
    session.add(
        AuditLog(
            actor=event.actor,
            action=event.action,
            entity_id=event.entity.id,
            details=to_jsonable_python(event.details),
        )
    )
