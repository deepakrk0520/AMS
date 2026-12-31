import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select

from ams.actions import service
from ams.actions.models import ActionStatus, ProposedAction
from ams.actions.schemas import ActionOut, Decision
from ams.database import SessionDep
from ams.pagination import Page, Paging, paginate
from ams.security import Operator, get_current_user

router = APIRouter(prefix="/actions", tags=["Proposed actions"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Page[ActionOut])
def list_actions(
    session: SessionDep, paging: Paging, status: ActionStatus | None = None, incident_id: uuid.UUID | None = None
):
    """Newest first."""
    filters = {"status": status, "incident_id": incident_id}
    query = select(ProposedAction).filter_by(**{name: value for name, value in filters.items() if value})
    return paginate(session, query.order_by(ProposedAction.id.desc()), paging)


@router.post("/{id}/decision", response_model=ActionOut)
def decide(session: SessionDep, operator: Operator, id: uuid.UUID, decision: Decision):
    """Records the decision. If the action has a `command`, an approval also starts it."""
    return service.decide(session, operator, id, decision)
