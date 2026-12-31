"""Stores messages for other systems and sends them later, as often as necessary."""

import logging
import random
from datetime import UTC, datetime, timedelta
from typing import Protocol

import httpx
from sqlalchemy import exists, select
from sqlalchemy.orm import Session, aliased

from ams.config import Settings, settings
from ams.database import SessionLocal
from ams.events import SYSTEM, Event, publish, subscribe
from ams.incidents.models import Incident
from ams.integrations.auth import ClientCredentials
from ams.integrations.chat import Chat
from ams.integrations.http import PermanentError, TemporaryError
from ams.integrations.models import Delivery, DeliveryStatus
from ams.integrations.servicenow import ServiceNow
from ams.integrations.webhook import Webhook

log = logging.getLogger(__name__)

# The pauses grow from 10 seconds to 3 hours, together at most 9 hours.
MAX_ATTEMPTS = 13
LONGEST_PAUSE = timedelta(hours=3)


class Channel(Protocol):
    """A connection to another system (Strategy)."""

    name: str

    def message(self, event: Event) -> dict | None:
        """What has to be sent about this event. None: this system is not interested."""

    def send(self, session: Session, delivery: Delivery) -> None:
        """Raises TemporaryError or PermanentError."""


def create_channels(settings: Settings, transport: httpx.BaseTransport | None = None) -> list[Channel]:
    """Only the systems for which there are settings. The tests pass a transport that simulates the network."""

    def http(**options) -> httpx.Client:
        return httpx.Client(timeout=10, transport=transport, **options)

    channels = []
    if url := settings.servicenow_url:
        auth = ClientCredentials(
            f"{url}/oauth_token.do", settings.servicenow_client_id, settings.servicenow_client_secret
        )
        channels.append(ServiceNow(http(base_url=url, auth=auth), settings.servicenow_close_code))
    if url := settings.chat_webhook_url:
        channels.append(Chat(http(), url, settings.public_url))
    if url := settings.webhook_url:
        channels.append(Webhook(http(), url, settings.webhook_secret))
    return channels


channels = create_channels(settings)


@subscribe
def store_messages(session: Session, event: Event) -> None:
    """In the same transaction as the change, so no message is lost and none reports what never happened."""
    if isinstance(event.entity, Incident) and event.action != "integration.failed":
        for channel in channels:
            message = channel.message(event)
            if message is not None:
                session.add(Delivery(channel=channel.name, incident=event.entity, event=event.action, message=message))


def send_all() -> None:
    for channel in channels:
        while send_next(channel):
            pass


def send_next(channel: Channel) -> bool:
    """Sends one message. False: there is nothing more to do, or the other system has a problem."""
    with SessionLocal.begin() as session:
        delivery = next_due(session, channel.name)
        if delivery is None:
            return False
        delivery.attempts += 1
        try:
            with session.begin_nested():  # an error undoes only what the channel has changed
                channel.send(session, delivery)
            delivery.status = DeliveryStatus.DELIVERED
            delivery.error = ""
        except TemporaryError as error:
            postpone(session, delivery, error)
            return False
        except PermanentError as error:
            give_up(session, delivery, str(error))
        except Exception as error:
            # A bug with one message must not hold up all others.
            log.exception("Sending failed", extra={"channel": channel.name, "delivery": delivery.id})
            give_up(session, delivery, type(error).__name__)
        return True


def next_due(session: Session, channel: str) -> Delivery | None:
    """The oldest message that is due. Messages about the same incident keep their order.

    Locked, so several workers never send the same message at the same time.
    """
    earlier = aliased(Delivery)
    query = (
        select(Delivery)
        .where(
            Delivery.channel == channel,
            Delivery.status == DeliveryStatus.PENDING,
            Delivery.next_attempt_at <= datetime.now(UTC),
            ~exists().where(
                earlier.channel == channel,
                earlier.incident_id == Delivery.incident_id,
                earlier.status == DeliveryStatus.PENDING,
                earlier.id < Delivery.id,
            ),
        )
        .order_by(Delivery.id)
        .limit(1)
        .with_for_update(of=Delivery, skip_locked=True)
    )
    return session.scalar(query)


def postpone(session: Session, delivery: Delivery, error: TemporaryError) -> None:
    """Each pause is twice as long as the last one. The random part keeps many messages from returning at once."""
    if delivery.attempts == MAX_ATTEMPTS:
        return give_up(session, delivery, str(error))
    pause = min(timedelta(seconds=10 * 2 ** (delivery.attempts - 1)), LONGEST_PAUSE) * random.uniform(0.5, 1)
    delivery.next_attempt_at = datetime.now(UTC) + max(pause, timedelta(seconds=error.retry_after))
    delivery.error = str(error)
    log.warning(
        "Message postponed", extra={"channel": delivery.channel, "attempts": delivery.attempts, "error": str(error)}
    )


def give_up(session: Session, delivery: Delivery, reason: str) -> None:
    delivery.status = DeliveryStatus.FAILED
    delivery.error = reason
    details = {"channel": delivery.channel, "event": delivery.event, "error": reason}
    log.error("Message failed", extra=details)
    publish(session, Event(SYSTEM, "integration.failed", delivery.incident, details))


def retry(session: Session, delivery: Delivery) -> None:
    delivery.status = DeliveryStatus.PENDING
    delivery.attempts = 0
    delivery.next_attempt_at = datetime.now(UTC)


def read_changes() -> None:
    for channel in channels:
        if isinstance(channel, ServiceNow):
            try:
                with SessionLocal.begin() as session:
                    channel.read_changes(session)
            except (TemporaryError, PermanentError) as error:
                log.warning("ServiceNow could not be read: %s", error)
