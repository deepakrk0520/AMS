import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, update

from ams.database import SessionDep
from ams.notifications.models import Notification
from ams.pagination import Page, Paging, paginate
from ams.security import CurrentUser

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    message: str
    created_at: datetime
    read_at: datetime | None


@router.get("", response_model=Page[NotificationOut])
def list_notifications(session: SessionDep, user: CurrentUser, paging: Paging, unread: bool = False):
    """Your own, newest first."""
    query = select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc())
    if unread:
        query = query.where(Notification.read_at.is_(None))
    return paginate(session, query, paging)


@router.post("/read", status_code=204)
def mark_all_read(session: SessionDep, user: CurrentUser) -> None:
    session.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=datetime.now(UTC))
    )
