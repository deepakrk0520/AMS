import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ams.actions.models import ActionStatus, ProposedAction
from ams.actions.schemas import ActionIn, Decision
from ams.audit.service import AI, audit
from ams.errors import conflict, get_or_404
from ams.incidents.models import Incident
from ams.notifications.service import notify_operators


def propose(session: Session, incident_id: uuid.UUID, data: ActionIn) -> ProposedAction:
    incident = get_or_404(session, Incident, incident_id)
    action = ProposedAction(incident=incident, **data.model_dump())
    session.add(action)
    session.flush()
    audit(session, AI, "incident.action_proposed", incident, {"title": action.title, "risk": action.risk})
    notify_operators(session, incident, f"Approval needed: {action.title}")
    return action


def decide(session: Session, actor: str, id: uuid.UUID, decision: Decision) -> ProposedAction:
    """A decision is final. The row is locked, so two people cannot decide at the same time."""
    action = get_or_404(session, ProposedAction, id, with_for_update={"of": ProposedAction})
    if action.status != ActionStatus.PENDING:
        raise conflict(f"The action is already {action.status}")
    action.status = decision.status
    action.comment = decision.comment
    action.decided_by = actor
    action.decided_at = datetime.now(UTC)
    details = {"title": action.title, "status": action.status, "comment": action.comment}
    audit(session, actor, "incident.action_decided", action.incident, details)
    return action
