from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.notifications.models import Notification
from ams.users.models import Role, User

if TYPE_CHECKING:
    from ams.incidents.models import Incident


def notify(session: Session, user: User, incident: Incident, message: str) -> None:
    session.add(Notification(user_id=user.id, incident_id=incident.id, message=message))


def notify_operators(session: Session, incident: Incident, message: str) -> None:
    """Tells everybody who can work on incidents."""
    for user in session.scalars(select(User).where(User.active, User.role != Role.VIEWER)):
        notify(session, user, incident, message)
