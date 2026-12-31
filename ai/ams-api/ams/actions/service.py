import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ams.actions import policy
from ams.actions.models import ActionStatus, ProposedAction, Risk
from ams.actions.schemas import ActionIn, Decision
from ams.errors import Conflict, Forbidden, get_or_fail
from ams.events import AI, SYSTEM, Event, publish
from ams.incidents.models import ACTIVE, Analysis, Incident
from ams.remediation import service as remediation
from ams.remediation.catalog import CATALOG
from ams.users.models import Role, User

log = logging.getLogger(__name__)

# After this time, the situation has probably changed, and an old approval would be dangerous.
TIME_TO_DECIDE = timedelta(hours=4)
REMEMBER_REJECTIONS = timedelta(days=30)


def propose(session: Session, incident_id: uuid.UUID, data: ActionIn) -> ProposedAction:
    """Our own rules decide how dangerous the action is, and who may approve it."""
    incident = get_or_fail(session, Incident, incident_id)
    assessment = policy.assess(describe(session, incident, data))
    action = ProposedAction(
        incident=incident,
        kind=data.kind,
        title=data.title,
        reason=data.reason,
        target=data.target,
        command=CATALOG[data.kind].describe(data.target)
        if remediation.is_runnable(session, incident, data.kind, data.target)
        else None,
        ai_risk=data.risk,
        risk=assessment.risk,
        score=assessment.score,
        risk_reasons=assessment.reasons,
        approver=assessment.approver,
        status=ActionStatus.BLOCKED if assessment.forbidden else ActionStatus.PENDING,
        expires_at=datetime.now(UTC) + TIME_TO_DECIDE,
    )
    session.add(action)
    session.flush()
    details = {
        "title": action.title,
        "kind": action.kind,
        "risk": action.risk,
        "score": action.score,
        "reasons": action.risk_reasons,
        "approver": action.approver,
        "command": action.command,
        "policy": policy.VERSION,
    }
    name = "incident.action_blocked" if assessment.forbidden else "incident.action_proposed"
    publish(session, Event(AI, name, incident, details))
    return action


def describe(session: Session, incident: Incident, data: ActionIn) -> policy.Proposal:
    """What the rules need to know."""
    analysis = session.scalar(
        select(Analysis).where(Analysis.incident_id == incident.id).order_by(Analysis.id.desc()).limit(1)
    )
    rejected = (
        select(ProposedAction.id)
        .join(ProposedAction.incident)
        .where(
            Incident.service_id == incident.service_id,
            ProposedAction.title.ilike(data.title, escape="\\"),
            ProposedAction.status == ActionStatus.REJECTED,
            ProposedAction.created_at > datetime.now(UTC) - REMEMBER_REJECTIONS,
        )
    )
    return policy.Proposal(
        kind=data.kind,
        title=data.title,
        reason=data.reason,
        ai_risk=data.risk,
        confidence=max([cause["confidence"] for cause in analysis.possible_causes], default=0) if analysis else 0,
        suspicious=bool(analysis and analysis.warnings),
        rejected_before=session.scalar(rejected.limit(1)) is not None,
        did_not_help=remediation.did_not_help(session, incident.service_id, data.kind, data.target),
    )


def decisions(session: Session, incident_ids: list[uuid.UUID], limit: int = 10) -> list[ProposedAction]:
    """What people decided during these incidents. The AI backend learns from it."""
    query = (
        select(ProposedAction)
        .where(
            ProposedAction.incident_id.in_(incident_ids),
            ProposedAction.status.in_([ActionStatus.APPROVED, ActionStatus.REJECTED]),
        )
        .order_by(ProposedAction.id.desc())
        .limit(limit)
    )
    return session.scalars(query).all()


def decide(session: Session, user: User, id: uuid.UUID, decision: Decision) -> ProposedAction:
    """A decision is final. The row is locked, so two people cannot decide at the same time."""
    action = get_or_fail(session, ProposedAction, id, with_for_update={"of": ProposedAction})
    if action.status != ActionStatus.PENDING:
        raise Conflict(f"The action is already {action.status}")
    if action.expires_at < datetime.now(UTC) or action.incident.status not in ACTIVE:
        raise Conflict("It is too late for a decision: the time or the incident is over")
    if decision.status == ActionStatus.APPROVED:
        check_approval(user, action, decision)

    action.status = decision.status
    action.comment = decision.comment
    action.decided_by = user.email
    action.decided_at = datetime.now(UTC)
    details = {
        "title": action.title,
        "status": action.status,
        "comment": action.comment,
        "risk": action.risk,
        "role": user.role,
    }
    publish(session, Event(user.email, "incident.action_decided", action.incident, details))
    if action.command and action.status == ActionStatus.APPROVED:
        remediation.start(session, action)
    return action


def check_approval(user: User, action: ProposedAction, decision: Decision) -> None:
    """Rejecting is always safe, so only approvals have conditions."""
    if action.approver == Role.ADMIN and user.role != Role.ADMIN:
        log.warning("Approval refused", extra={"action_id": action.id, "user_id": user.id, "role": user.role})
        raise Forbidden("Only an admin may approve an action with a high risk")
    if action.risk == Risk.HIGH and not decision.comment.strip():
        raise Conflict("Please write why you approve an action with a high risk")


def expire(session: Session) -> None:
    """Closes proposals that nobody should approve any more."""
    query = (
        select(ProposedAction)
        .join(ProposedAction.incident)
        .where(
            ProposedAction.status == ActionStatus.PENDING,
            or_(ProposedAction.expires_at < datetime.now(UTC), Incident.status.not_in(ACTIVE)),
        )
        .with_for_update(of=ProposedAction, skip_locked=True)
    )
    for action in session.scalars(query):
        action.status = ActionStatus.EXPIRED
        publish(session, Event(SYSTEM, "incident.action_expired", action.incident, {"title": action.title}))
