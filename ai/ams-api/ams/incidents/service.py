import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.audit.models import AuditLog
from ams.audit.service import AI, audit
from ams.errors import conflict, get_or_404
from ams.incidents.models import ACTIVE, ALLOWED_CHANGES, Analysis, Incident, IncidentStatus
from ams.incidents.schemas import AnalysisIn, IncidentCreate, IncidentUpdate
from ams.notifications.service import notify, notify_operators
from ams.services.models import Service
from ams.users.models import Role, User


def open_incident(session: Session, actor: str, **values: Any) -> Incident:
    incident = Incident(status=IncidentStatus.OPEN, **values)
    session.add(incident)
    session.flush()
    audit(session, actor, "incident.opened", incident, {"title": incident.title, "severity": incident.severity})
    notify_operators(session, incident, f"{incident.severity} incident: {incident.title}")
    return incident


def create_incident(session: Session, actor: str, data: IncidentCreate) -> Incident:
    get_or_404(session, Service, data.service_id)
    return open_incident(session, actor, **data.model_dump())


def update_incident(session: Session, actor: str, id: uuid.UUID, data: IncidentUpdate) -> Incident:
    incident = get_or_404(session, Incident, id, with_for_update={"of": Incident})
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(incident, field, value)
    if changes.get("assignee_id"):
        assignee = get_or_404(session, User, incident.assignee_id)
        if not assignee.active or assignee.role == Role.VIEWER:
            raise conflict("Only active operators and admins can be assigned")
        notify(session, assignee, incident, f"Assigned to you: {incident.title}")
    audit(session, actor, "incident.updated", incident, changes)
    session.flush()
    session.refresh(incident)
    return incident


def change_status(session: Session, actor: str, id: uuid.UUID, status: IncidentStatus, comment: str = "") -> Incident:
    incident = get_or_404(session, Incident, id, with_for_update={"of": Incident})
    if status not in ALLOWED_CHANGES[incident.status]:
        raise conflict(f"An incident cannot change from {incident.status} to {status}")
    details = {"from": incident.status, "to": status, "comment": comment}
    incident.status = status
    if status == IncidentStatus.RESOLVED:
        incident.resolved_at = datetime.now(UTC)
    elif status == IncidentStatus.INVESTIGATING:
        incident.resolved_at = None
    audit(session, actor, "incident.status_changed", incident, details)
    return incident


def add_comment(session: Session, actor: str, id: uuid.UUID, text: str) -> None:
    audit(session, actor, "incident.commented", get_or_404(session, Incident, id), {"text": text})


def timeline(session: Session, id: uuid.UUID) -> list[AuditLog]:
    """Everything that happened to the incident, oldest first. It is simply its part of the audit log."""
    incident = get_or_404(session, Incident, id)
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


def add_analysis(session: Session, id: uuid.UUID, data: AnalysisIn) -> Analysis:
    incident = get_or_404(session, Incident, id)
    analysis = Analysis(incident_id=id, **data.model_dump())
    session.add(analysis)
    session.flush()
    audit(session, AI, "incident.analysed", incident, {"analysis_id": analysis.id, "summary": analysis.summary})
    notify_operators(session, incident, f"Analysis ready: {incident.title}")
    return analysis
