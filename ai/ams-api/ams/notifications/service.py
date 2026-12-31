from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.events import Event, subscribe
from ams.notifications.models import Notification
from ams.users.models import Role, User


@subscribe
def notify(session: Session, event: Event) -> None:
    """Decides who hears about an event. All other events are only in the audit log."""
    incident = event.entity
    match event.action:
        case "incident.opened":
            tell_operators(session, incident, f"{incident.severity} incident: {incident.title}")
        case "incident.analysed":
            tell_operators(session, incident, f"Analysis ready: {incident.title}")
        case "incident.action_proposed":
            tell_operators(session, incident, f"Approval needed: {event.details['title']}")
        case "incident.action_blocked":
            tell_operators(session, incident, f"Blocked, the AI proposed something forbidden: {incident.title}")
        case "incident.remediation_finished":
            tell_operators(session, incident, f"{describe(event.details['status'])}: {incident.title}")
        case "incident.reminded":
            tell_operators(session, incident, f"Nobody is working on: {incident.title}")
        case "integration.failed":
            tell_operators(session, incident, f"Not sent to {event.details['channel']}: {incident.title}")
        case "incident.updated" if event.details.get("assignee_id"):
            tell(session, event.details["assignee_id"], incident, f"Assigned to you: {incident.title}")


def describe(status: str) -> str:
    texts = {"SUCCEEDED": "Repaired", "ROLLED_BACK": "The repair did not help and was taken back"}
    return texts.get(status, "The repair did not work, please look")


def tell(session: Session, user_id, incident, message: str) -> None:
    session.add(Notification(user_id=user_id, incident_id=incident.id, message=message))


def tell_operators(session: Session, incident, message: str) -> None:
    """Everybody who can work on incidents."""
    for user_id in session.scalars(select(User.id).where(User.active, User.role != Role.VIEWER)):
        tell(session, user_id, incident, message)
