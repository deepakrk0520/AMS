"""Work that runs in the background, in its own process (Celery). Redis hands the tasks over."""

import uuid
from datetime import UTC, datetime, timedelta

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import delete, select

from ams.actions import service as actions
from ams.config import settings
from ams.database import SessionLocal
from ams.events import SYSTEM, Event, publish
from ams.incidents.models import Incident, IncidentStatus, Severity
from ams.integrations import delivery
from ams.integrations.models import Delivery, DeliveryStatus
from ams.remediation import runner
from ams.services.models import HealthCheck, Service
from ams.services.service import check_health

app = Celery("ams", broker=settings.redis_url)
app.conf.task_ignore_result = True
app.conf.broker_connection_retry_on_startup = True
app.conf.beat_schedule = {
    "check services": {"task": "ams.tasks.check_all_services", "schedule": 60, "options": {"expires": 50}},
    "remind": {"task": "ams.tasks.remind_about_open_incidents", "schedule": 60, "options": {"expires": 50}},
    "repair": {"task": "ams.tasks.advance_remediations", "schedule": 5, "options": {"expires": 5}},
    "expire": {"task": "ams.tasks.expire_actions", "schedule": 60, "options": {"expires": 50}},
    "send": {"task": "ams.tasks.send_messages", "schedule": 5, "options": {"expires": 5}},
    "read tickets": {"task": "ams.tasks.read_tickets", "schedule": 30, "options": {"expires": 25}},
    "clean up": {"task": "ams.tasks.delete_old_data", "schedule": crontab(hour=3, minute=0)},
}

REMIND_AFTER = timedelta(minutes=15)
KEEP = timedelta(days=30)


@app.task
def check_all_services() -> None:
    """One task per service, so that a slow service does not hold up the others."""
    with SessionLocal() as session:
        for id in session.scalars(select(Service.id).where(Service.health_url.is_not(None))):
            check_service.delay(str(id))


@app.task
def check_service(id: str) -> None:
    with SessionLocal.begin() as session:
        if service := session.get(Service, uuid.UUID(id)):
            check_health(session, service)


@app.task
def remind_about_open_incidents() -> None:
    """Critical incidents that nobody has started to work on are announced a second time."""
    now = datetime.now(UTC)
    query = select(Incident).where(
        Incident.status == IncidentStatus.OPEN,
        Incident.severity == Severity.CRITICAL,
        Incident.created_at < now - REMIND_AFTER,
        Incident.reminded_at.is_(None),
    )
    with SessionLocal.begin() as session:
        for incident in session.scalars(query.with_for_update(of=Incident, skip_locked=True)):
            incident.reminded_at = now
            publish(session, Event(SYSTEM, "incident.reminded", incident))


@app.task
def expire_actions() -> None:
    """Proposals that nobody has decided about in time."""
    with SessionLocal.begin() as session:
        actions.expire(session)


@app.task
def advance_remediations() -> None:
    """Carries out approved actions, step by step."""
    runner.advance_all()


@app.task
def delete_old_data() -> None:
    before = datetime.now(UTC) - KEEP
    with SessionLocal.begin() as session:
        session.execute(delete(HealthCheck).where(HealthCheck.created_at < before))
        session.execute(
            delete(Delivery).where(Delivery.created_at < before, Delivery.status == DeliveryStatus.DELIVERED)
        )


@app.task
def send_messages() -> None:
    """To ServiceNow, the chat and the webhook."""
    delivery.send_all()


@app.task
def read_tickets() -> None:
    """What has changed in ServiceNow?"""
    delivery.read_changes()
