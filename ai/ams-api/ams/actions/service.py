import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.actions.models import ActionStatus, ProposedAction
from ams.actions.schemas import ActionIn, Decision
from ams.errors import Conflict, get_or_fail
from ams.events import AI, Event, publish
from ams.incidents.models import Incident


def propose(session: Session, incident_id: uuid.UUID, data: ActionIn) -> ProposedAction:
    incident = get_or_fail(session, Incident, incident_id)
    action = ProposedAction(incident=incident, **data.model_dump())
    session.add(action)
    session.flush()
    publish(session, Event(AI, "incident.action_proposed", incident, {"title": action.title, "risk": action.risk}))
    return action


def decisions(session: Session, incident_ids: list[uuid.UUID], limit: int = 10) -> list[ProposedAction]:
    """What people decided during these incidents. The AI backend learns from it."""
    query = (
        select(ProposedAction)
        .where(ProposedAction.incident_id.in_(incident_ids), ProposedAction.status != ActionStatus.PENDING)
        .order_by(ProposedAction.id.desc())
        .limit(limit)
    )
    return session.scalars(query).all()


def decide(session: Session, actor: str, id: uuid.UUID, decision: Decision) -> ProposedAction:
    """A decision is final. The row is locked, so two people cannot decide at the same time."""
    action = get_or_fail(session, ProposedAction, id, with_for_update={"of": ProposedAction})
    if action.status != ActionStatus.PENDING:
        raise Conflict(f"The action is already {action.status}")
    action.status = decision.status
    action.comment = decision.comment
    action.decided_by = actor
    action.decided_at = datetime.now(UTC)
    details = {"title": action.title, "status": action.status, "comment": action.comment}
    publish(session, Event(actor, "incident.action_decided", action.incident, details))
    return action
