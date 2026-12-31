import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select

from ams.database import SessionDep
from ams.errors import Conflict, get_or_fail
from ams.integrations import delivery
from ams.integrations.models import Delivery, DeliveryStatus
from ams.pagination import Page, Paging, paginate
from ams.security import require
from ams.users.models import Role

router = APIRouter(prefix="/integrations", tags=["Integrations"], dependencies=[Depends(require(Role.ADMIN))])


class IntegrationOut(BaseModel):
    name: str
    pending: int
    failed: int


class DeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    channel: str
    incident_id: uuid.UUID
    event: str
    status: DeliveryStatus
    attempts: int
    next_attempt_at: datetime
    error: str
    created_at: datetime


@router.get("", response_model=list[IntegrationOut])
def list_integrations(session: SessionDep):
    """The systems that are connected, and how many messages have not arrived."""
    query = select(Delivery.channel, Delivery.status, func.count()).group_by(Delivery.channel, Delivery.status)
    counts = {(channel, status): count for channel, status, count in session.execute(query)}
    return [
        {
            "name": channel.name,
            "pending": counts.get((channel.name, DeliveryStatus.PENDING), 0),
            "failed": counts.get((channel.name, DeliveryStatus.FAILED), 0),
        }
        for channel in delivery.channels
    ]


@router.get("/deliveries", response_model=Page[DeliveryOut])
def list_deliveries(session: SessionDep, paging: Paging, status: DeliveryStatus | None = None):
    """Newest first."""
    query = select(Delivery).order_by(Delivery.id.desc())
    if status:
        query = query.where(Delivery.status == status)
    return paginate(session, query, paging)


@router.post("/deliveries/{id}/retry", response_model=DeliveryOut)
def retry(session: SessionDep, id: uuid.UUID):
    failed = get_or_fail(session, Delivery, id, with_for_update={"of": Delivery})
    if failed.status != DeliveryStatus.FAILED:
        raise Conflict(f"The message is {failed.status}")
    delivery.retry(session, failed)
    return failed
