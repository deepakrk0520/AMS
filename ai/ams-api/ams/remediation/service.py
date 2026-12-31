"""When may an approved action run? And what do we learn from earlier ones?"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ams.actions.models import ActionKind, ProposedAction
from ams.config import settings
from ams.errors import Conflict
from ams.events import SYSTEM, Event, publish
from ams.incidents.models import Incident
from ams.remediation.catalog import CATALOG
from ams.remediation.models import UNFINISHED, Remediation, RemediationStatus
from ams.services.dependencies import upstream
from ams.services.models import Service

# Whoever restarts something again and again hides the problem instead of solving it.
MAX_PER_HOUR = 2
REMEMBER = timedelta(days=90)


def is_runnable(session: Session, incident: Incident, kind: ActionKind, target: str | None) -> bool:
    """Only what we know how to do, where it is allowed, and only for the incident's service or what that depends on."""
    return (
        settings.remediation_enabled
        and kind in CATALOG
        and target in settings.remediation_targets
        and target in upstream(session, incident.service) | {incident.service.name}
    )


def start(session: Session, action: ProposedAction) -> None:
    """Part of the approval: both are saved, or none."""
    # The lock on the service keeps two approvals from starting two remediations at the same time.
    session.scalar(select(Service).where(Service.name == action.target).with_for_update())
    earlier = select(func.count()).select_from(Remediation).where(Remediation.target == action.target)
    if session.scalar(earlier.where(Remediation.status.in_(UNFINISHED))):
        raise Conflict(f"Another action is running for {action.target}. Wait until it has ended")
    an_hour_ago = datetime.now(UTC) - timedelta(hours=1)
    started = earlier.where(Remediation.created_at > an_hour_ago, Remediation.status != RemediationStatus.ABORTED)
    if session.scalar(started) >= MAX_PER_HOUR:
        raise Conflict(f"AMS has already tried {MAX_PER_HOUR} times within an hour. Please look for the cause yourself")
    session.add(Remediation(action=action, kind=action.kind, target=action.target, status_since=datetime.now(UTC)))
    publish(session, Event(SYSTEM, "incident.remediation_queued", action.incident, {"command": action.command}))


def experience(session: Session, service_id: uuid.UUID) -> list[dict]:
    """How often has each action helped during incidents of this service? The most successful first."""
    succeeded = func.count().filter(Remediation.status == RemediationStatus.SUCCEEDED)
    query = (
        select(Remediation.kind, Remediation.target, func.count(), succeeded)
        .join(Remediation.action)
        .join(ProposedAction.incident)
        .where(
            Incident.service_id == service_id,
            Remediation.status.not_in([*UNFINISHED, RemediationStatus.ABORTED]),
            Remediation.created_at > datetime.now(UTC) - REMEMBER,
        )
        .group_by(Remediation.kind, Remediation.target)
    )
    found = [
        {"kind": kind, "target": target, "tried": tried, "helped": helped}
        for kind, target, tried, helped in session.execute(query)
    ]
    return sorted(found, key=lambda row: row["helped"] / row["tried"], reverse=True)


def recommend(session: Session, incident: Incident) -> list[dict]:
    """The actions that AMS could run for this incident, with our experience. The AI chooses, or proposes nothing."""
    known = {(row["kind"], row["target"]): row for row in experience(session, incident.service_id)}
    options = []
    for target in settings.remediation_targets:
        for kind, command in CATALOG.items():
            if is_runnable(session, incident, kind, target):
                row = known.get((kind, target), {"tried": 0, "helped": 0})
                options.append(
                    {
                        "kind": kind,
                        "target": target,
                        "description": command.describe(target),
                        "tried": row["tried"],
                        "helped": row["helped"],
                    }
                )
    return options


def did_not_help(session: Session, service_id: uuid.UUID, kind: ActionKind, target: str | None) -> bool:
    """Did the latest attempt fail?"""
    query = (
        select(Remediation.status)
        .join(Remediation.action)
        .join(ProposedAction.incident)
        .where(
            Incident.service_id == service_id,
            Remediation.kind == kind,
            Remediation.target == target,
            Remediation.status.not_in([*UNFINISHED, RemediationStatus.ABORTED]),
        )
        .order_by(Remediation.id.desc())
        .limit(1)
    )
    return session.scalar(query) in (RemediationStatus.FAILED, RemediationStatus.ROLLED_BACK)
