"""Turns alerts into incidents and ends the incidents when the alerts are over."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ams.events import ALERTMANAGER, Event, publish
from ams.incidents.models import ACTIVE, Alert, AlertStatus, Incident, IncidentStatus, Severity
from ams.incidents.schemas import WebhookAlert
from ams.incidents.service import change_status, open_incident
from ams.services.models import Service
from ams.services.service import lock_by_name

SEVERITIES = {"critical": Severity.CRITICAL, "warning": Severity.WARNING}
ORDER = list(Severity)


def receive(session: Session, message: WebhookAlert, actor: str = ALERTMANAGER) -> None:
    """Monitoring systems repeat their messages, so the same message may arrive any number of times."""
    service = lock_by_name(session, message.labels.get("service", "unknown"))
    # Known if it is still firing, or if this occurrence is already over.
    alert = session.scalar(
        select(Alert)
        .where(Alert.fingerprint == message.fingerprint)
        .where(or_(Alert.status == AlertStatus.FIRING, Alert.starts_at == message.startsAt))
        .order_by(Alert.status)
    )
    if message.status == "firing" and alert is None:
        fire(session, service, message, actor)
    elif message.status == "resolved" and alert and alert.status == AlertStatus.FIRING:
        resolve(session, alert, message, actor)


def fire(session: Session, service: Service, message: WebhookAlert, actor: str) -> None:
    name = message.labels["alertname"]
    summary = message.annotations.get("summary", "")
    title = f"{name}: {summary}" if summary else name
    severity = SEVERITIES.get(message.labels.get("severity"), Severity.INFO)

    # One problem often raises several alerts, so a service has only one active incident.
    incident = session.scalar(
        select(Incident).where(Incident.service_id == service.id, Incident.status.in_(ACTIVE)).order_by(Incident.id)
    ) or open_incident(session, actor, title=title, severity=severity, service_id=service.id)
    incident.severity = max(incident.severity, severity, key=ORDER.index)
    incident.alerts.append(
        Alert(
            fingerprint=message.fingerprint,
            name=name,
            severity=severity,
            status=AlertStatus.FIRING,
            summary=summary or name,
            labels=message.labels,
            starts_at=message.startsAt,
        )
    )
    publish(session, Event(actor, "alert.firing", incident, {"alert": name, "summary": summary}))


def resolve(session: Session, alert: Alert, message: WebhookAlert, actor: str) -> None:
    alert.status = AlertStatus.RESOLVED
    alert.ends_at = message.endsAt
    incident = alert.incident
    publish(session, Event(actor, "alert.resolved", incident, {"alert": alert.name}))
    if incident.status in ACTIVE and all(a.status == AlertStatus.RESOLVED for a in incident.alerts):
        change_status(session, actor, incident.id, IncidentStatus.RESOLVED, "All alerts have ended")
