import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ams.actions.policy import find_forbidden
from ams.audit.models import AuditLog
from ams.errors import Conflict, get_or_fail
from ams.events import AI, ALERTMANAGER, MONITORING, SYSTEM, Event, publish
from ams.incidents.models import ACTIVE, ALLOWED_CHANGES, Analysis, Incident, IncidentStatus
from ams.incidents.schemas import AnalysisIn, IncidentCreate, IncidentUpdate
from ams.services.models import Service
from ams.users.models import Role, User


def open_incident(session: Session, actor: str, **values: Any) -> Incident:
    incident = Incident(status=IncidentStatus.OPEN, **values)
    session.add(incident)
    session.flush()
    publish(
        session, Event(actor, "incident.opened", incident, {"title": incident.title, "severity": incident.severity})
    )
    return incident


def create_incident(session: Session, actor: str, data: IncidentCreate) -> Incident:
    get_or_fail(session, Service, data.service_id)
    return open_incident(session, actor, **data.model_dump())


def update_incident(session: Session, actor: str, id: uuid.UUID, data: IncidentUpdate) -> Incident:
    incident = get_or_fail(session, Incident, id, with_for_update={"of": Incident})
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(incident, field, value)
    if changes.get("assignee_id"):
        assignee = get_or_fail(session, User, incident.assignee_id)
        if not assignee.active or assignee.role == Role.VIEWER:
            raise Conflict("Only active operators and admins can be assigned")
    publish(session, Event(actor, "incident.updated", incident, changes))
    session.flush()
    session.refresh(incident)
    return incident


def change_status(session: Session, actor: str, id: uuid.UUID, status: IncidentStatus, comment: str = "") -> Incident:
    incident = get_or_fail(session, Incident, id, with_for_update={"of": Incident})
    if status not in ALLOWED_CHANGES[incident.status]:
        raise Conflict(f"An incident cannot change from {incident.status} to {status}")
    details = {"from": incident.status, "to": status, "comment": comment}
    incident.status = status
    if status == IncidentStatus.RESOLVED:
        incident.resolved_at = datetime.now(UTC)
    elif status == IncidentStatus.INVESTIGATING:
        incident.resolved_at = None
    publish(session, Event(actor, "incident.status_changed", incident, details))
    return incident


def add_comment(session: Session, actor: str, id: uuid.UUID, text: str) -> None:
    publish(session, Event(actor, "incident.commented", get_or_fail(session, Incident, id), {"text": text}))


def timeline(session: Session, id: uuid.UUID) -> list[AuditLog]:
    """Everything that happened to the incident, oldest first. It is simply its part of the audit log."""
    incident = get_or_fail(session, Incident, id)
    return session.scalars(select(AuditLog).where(AuditLog.entity_id == incident.id).order_by(AuditLog.id)).all()


# --- For the AI backend


def waiting_for_analysis(session: Session) -> list[Incident]:
    query = select(Incident).where(Incident.status.in_(ACTIVE), ~Incident.analyses.any()).order_by(Incident.id)
    return session.scalars(query).all()


def earlier_incidents(session: Session, incident: Incident) -> list[Incident]:
    """The latest finished incidents of the same service. Their analyses may explain the new one."""
    query = (
        select(Incident)
        .where(
            Incident.service_id == incident.service_id,
            Incident.status.not_in(ACTIVE),
            Incident.id != incident.id,
        )
        .order_by(Incident.id.desc())
        .limit(5)
    )
    return session.scalars(query).all()


def finished_incidents(session: Session) -> list[Incident]:
    """The latest finished incidents of all services."""
    query = (
        select(Incident)
        .where(Incident.status.not_in(ACTIVE))
        .options(selectinload(Incident.alerts), selectinload(Incident.analyses))
        .order_by(Incident.id.desc())
        .limit(200)
    )
    return session.scalars(query).all()


def notes(session: Session, incident_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
    """What people wrote during these incidents, oldest first."""
    query = select(AuditLog).where(
        AuditLog.entity_id.in_(incident_ids),
        AuditLog.action.in_(["incident.commented", "incident.status_changed"]),
        AuditLog.actor.not_in([SYSTEM, ALERTMANAGER, MONITORING, AI]),
    )
    found = defaultdict(list)
    for entry in session.scalars(query.order_by(AuditLog.id)):
        text = entry.details.get("text") or entry.details.get("comment")
        if text:
            found[entry.entity_id].append(text)
    return found


def add_analysis(session: Session, id: uuid.UUID, data: AnalysisIn) -> Analysis:
    incident = get_or_fail(session, Incident, id)
    analysis = Analysis(incident_id=id, **data.model_dump())
    # People follow these steps by hand, so there is no approval in between that could stop them.
    for what in find_forbidden("\n".join(data.next_steps)):
        analysis.warnings.append(f"Do not follow the steps without checking them: one of them {what}")
    session.add(analysis)
    session.flush()
    details = {"analysis_id": analysis.id, "summary": analysis.summary, "warnings": analysis.warnings}
    publish(session, Event(AI, "incident.analysed", incident, details))
    return analysis
