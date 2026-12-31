"""Moves each remediation one step further. The worker calls this every few seconds.

QUEUED -> RUNNING -> VERIFYING -> SUCCEEDED
   |                     |
   +-> ABORTED           +-> ROLLING_BACK -> ROLLED_BACK, or FAILED if there is nothing to take back
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.config import settings
from ams.database import SessionLocal
from ams.events import SYSTEM, Event, publish
from ams.incidents.models import ACTIVE, AlertStatus
from ams.remediation.catalog import CATALOG
from ams.remediation.executor import Executor, NoAnswer, Refused, executor
from ams.remediation.models import UNFINISHED, Remediation, RemediationStatus

log = logging.getLogger(__name__)

START_WITHIN = timedelta(minutes=5)  # later, the approval is too old
LONGEST_RUN = timedelta(minutes=2)
SETTLE = timedelta(seconds=30)  # right after the change, everything looks good for a moment
HELP_WITHIN = timedelta(minutes=10)  # Prometheus needs a few minutes to notice that a problem is over
ROLL_BACK_WITHIN = timedelta(minutes=10)


def advance_all() -> None:
    with SessionLocal() as session:
        ids = session.scalars(select(Remediation.id).where(Remediation.status.in_(UNFINISHED))).all()
    for id in ids:
        try:
            advance(id, executor)
        except Exception:
            # One broken remediation must not stop the others. The time limits end it.
            log.exception("A step of a remediation failed", extra={"remediation_id": id})


def advance(id: uuid.UUID, executor: Executor) -> None:
    with SessionLocal.begin() as session:
        remediation = lock(session, id)
        if remediation is None:
            return
        was_queued = remediation.status == RemediationStatus.QUEUED
        match remediation.status:
            case RemediationStatus.QUEUED:
                begin(session, remediation, executor)
            case RemediationStatus.RUNNING if age(remediation) > LONGEST_RUN:
                # The worker has stopped in the middle. Doing it twice could be worse than not at all, so only look.
                move(session, remediation, RemediationStatus.VERIFYING, "The worker was interrupted")
            case RemediationStatus.VERIFYING:
                verify(session, remediation, executor)
            case RemediationStatus.ROLLING_BACK:
                roll_back(session, remediation, executor)
        may_run = was_queued and remediation.status == RemediationStatus.RUNNING
    # "RUNNING" is saved before anything happens. So a crash never leads to a second attempt.
    if may_run:
        run(id, executor)


def lock(session: Session, id: uuid.UUID) -> Remediation | None:
    """None: another worker is busy with it, or it has ended."""
    query = select(Remediation).where(Remediation.id == id, Remediation.status.in_(UNFINISHED))
    return session.scalar(query.with_for_update(of=Remediation, skip_locked=True))


def age(remediation: Remediation) -> timedelta:
    return datetime.now(UTC) - remediation.status_since


def begin(session: Session, remediation: Remediation, executor: Executor) -> None:
    """Everything is checked again: since the approval, somebody may have solved the problem or switched AMS off."""
    if not settings.remediation_enabled:
        return move(session, remediation, RemediationStatus.ABORTED, "Remediation is switched off")
    if remediation.action.incident.status not in ACTIVE:
        return move(session, remediation, RemediationStatus.ABORTED, "The incident is over")
    if age(remediation) > START_WITHIN:
        return move(session, remediation, RemediationStatus.ABORTED, "The executor did not answer in time")
    try:
        remediation.before = executor.state(remediation.target)
    except NoAnswer:
        return None  # nothing has happened yet, so the next round tries again
    except Refused as error:
        return move(session, remediation, RemediationStatus.ABORTED, str(error))
    return move(session, remediation, RemediationStatus.RUNNING)


def run(id: uuid.UUID, executor: Executor) -> None:
    """Without an open transaction, because a restart takes up to a minute."""
    with SessionLocal() as session:
        remediation = session.get(Remediation, id)
        kind, target, before = remediation.kind, remediation.target, remediation.before
    status, detail = RemediationStatus.VERIFYING, ""
    try:
        CATALOG[kind].run(executor, target, before)
    except Refused as error:
        status, detail = RemediationStatus.ABORTED, str(error)
    except NoAnswer as error:
        detail = f"No answer from the executor ({error}). The check will show whether it has happened"
    with SessionLocal.begin() as session:
        remediation = session.get(Remediation, id, with_for_update={"of": Remediation})
        if remediation.status == RemediationStatus.RUNNING:  # not if it took so long that the check has already begun
            move(session, remediation, status, detail)


def verify(session: Session, remediation: Remediation, executor: Executor) -> None:
    """Has it helped? The container must be healthy, and all alerts of the incident must have ended."""
    if age(remediation) < SETTLE:
        return
    problem = find_problem(remediation, executor)
    if problem is None:
        move(session, remediation, RemediationStatus.SUCCEEDED, "The container is healthy, and no alert is firing")
    elif age(remediation) > HELP_WITHIN:
        reversible = CATALOG[remediation.kind].reversible
        move(session, remediation, RemediationStatus.ROLLING_BACK if reversible else RemediationStatus.FAILED, problem)


def find_problem(remediation: Remediation, executor: Executor) -> str | None:
    try:
        state = executor.state(remediation.target)
    except (NoAnswer, Refused) as error:
        return f"The state is unknown: {error}"
    if not state["healthy"]:
        return "The container is not healthy"
    firing = [alert.name for alert in remediation.action.incident.alerts if alert.status == AlertStatus.FIRING]
    return f"Still firing: {', '.join(firing)}" if firing else None


def roll_back(session: Session, remediation: Remediation, executor: Executor) -> None:
    """Setting the old value twice does no harm, so this is repeated until it works."""
    try:
        CATALOG[remediation.kind].undo(executor, remediation.target, remediation.before)
    except (NoAnswer, Refused) as error:
        if age(remediation) > ROLL_BACK_WITHIN:
            move(session, remediation, RemediationStatus.FAILED, f"It could not be taken back: {error}")
    else:
        move(session, remediation, RemediationStatus.ROLLED_BACK, f"It did not help. {remediation.detail}")


def move(session: Session, remediation: Remediation, status: RemediationStatus, detail: str = "") -> None:
    """The only place where the status changes, so each step is in the timeline and in the audit log."""
    remediation.status = status
    remediation.status_since = datetime.now(UTC)
    remediation.detail = detail
    if status not in UNFINISHED:
        remediation.finished_at = remediation.status_since
    details = {"command": remediation.action.command, "status": status, "detail": detail}
    name = "incident.remediation_finished" if remediation.finished_at else "incident.remediation_moved"
    publish(session, Event(SYSTEM, name, remediation.action.incident, details))
    log.info("Remediation: %s", status, extra={"remediation_id": remediation.id, "detail": detail})
