"""Domain events (Observer): a service reports what happened, and does not know who is interested."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from ams.database import Base

# Names for actors that are not people.
SYSTEM = "system"
ALERTMANAGER = "alertmanager"
AI = "ai"
MONITORING = "monitoring"  # other monitoring systems than Alertmanager
SERVICENOW = "servicenow"


@dataclass(frozen=True)
class Event:
    actor: str
    action: str  # for example "incident.opened"
    entity: Base
    details: dict[str, Any] = field(default_factory=dict)


type Subscriber = Callable[[Session, Event], None]

subscribers: list[Subscriber] = []


def subscribe(subscriber: Subscriber) -> Subscriber:
    subscribers.append(subscriber)
    return subscriber


def publish(session: Session, event: Event) -> None:
    """Subscribers run at once and in the same transaction: the change, its audit entry and its
    notifications are saved together or not at all."""
    session.flush()
    for subscriber in subscribers:
        subscriber(session, event)
