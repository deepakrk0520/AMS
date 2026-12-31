"""Root cause analysis without AI: what do time, dependencies and history say?

The results are facts for the agents, and people see them, too.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ams.incidents.models import ACTIVE, Alert, Incident
from ams.services.dependencies import upstream
from ams.services.models import Service

BEFORE = timedelta(minutes=30)
AFTER = timedelta(minutes=5)  # alerts have different waiting times, so the cause can be reported a little later
REMEMBER = timedelta(days=90)


def started_at(incident: Incident) -> datetime:
    return min([alert.starts_at for alert in incident.alerts], default=incident.created_at)


def suspects(session: Session, incident: Incident) -> list[dict]:
    """Incidents of other services at the same time. First those that our service depends on, then the earliest."""
    start = started_at(incident)
    needed = upstream(session, incident.service)
    query = select(Incident).where(
        Incident.service_id != incident.service_id,
        # Roughly, so that few are loaded. The start of the alerts decides below.
        Incident.created_at.between(incident.created_at - 2 * BEFORE, incident.created_at + 2 * BEFORE),
    )
    found = []
    for other in session.scalars(query):
        minutes = (start - started_at(other)).total_seconds() / 60
        if -AFTER <= start - started_at(other) <= BEFORE:
            found.append(
                {
                    "incident_id": other.id,
                    "service": other.service.name,
                    "title": other.title,
                    "is_dependency": other.service.name in needed,
                    "minutes_before": round(minutes, 1),
                }
            )
    return sorted(found, key=lambda other: (not other["is_dependency"], -other["minutes_before"]))


def pattern(session: Session, incident: Incident) -> dict:
    """Does this happen again and again? Compares with earlier incidents of the service that had the same alerts."""
    names = {alert.name for alert in incident.alerts}
    query = (
        select(Incident)
        .where(
            Incident.service_id == incident.service_id,
            Incident.id != incident.id,
            Incident.status.not_in(ACTIVE),
            Incident.created_at > datetime.now(UTC) - REMEMBER,
            Incident.alerts.any(Alert.name.in_(names)),
        )
        .order_by(Incident.id)
    )
    similar = session.scalars(query).all()
    minutes = [(other.resolved_at - other.created_at).total_seconds() / 60 for other in similar if other.resolved_at]
    return {
        "alerts": sorted(names),
        "earlier_occurrences": len(similar),
        "last_occurrence": similar[-1].created_at if similar else None,
        "average_minutes": round(sum(minutes) / len(minutes)) if minutes else None,
    }


def frequent_patterns(session: Session) -> list[dict]:
    """The alerts that come back most often. Here, looking for the real cause is worth more than another restart."""
    count = func.count(Alert.incident_id.distinct())
    query = (
        select(Service.name, Alert.name, count, func.max(Alert.starts_at))
        .join(Alert.incident)
        .join(Incident.service)
        .where(Alert.starts_at > datetime.now(UTC) - REMEMBER)
        .group_by(Service.name, Alert.name)
        .having(count > 1)
        .order_by(count.desc())
        .limit(20)
    )
    return [
        {"service": service, "alert": alert, "incidents": incidents, "last_at": last}
        for service, alert, incidents, last in session.execute(query)
    ]
