import time
import uuid
from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ams.errors import Conflict, get_or_fail
from ams.events import SYSTEM, Event, publish
from ams.incidents.models import Incident
from ams.services.models import HealthCheck, Service, ServiceStatus
from ams.services.schemas import ServiceIn


def save_service(session: Session, actor: str, data: ServiceIn, id: uuid.UUID | None = None) -> Service:
    """Creates a service, or replaces the values of an existing one."""
    service = get_or_fail(session, Service, id) if id else Service()
    if session.scalar(select(Service).where(Service.name == data.name, Service.id != id)):
        raise Conflict(f"Service {data.name} already exists")
    values = data.model_dump(mode="json")
    for field, value in values.items():
        setattr(service, field, value)
    session.add(service)
    session.flush()
    publish(session, Event(actor, "service.updated" if id else "service.created", service, values))
    return service


def delete_service(session: Session, actor: str, id: uuid.UUID) -> None:
    service = get_or_fail(session, Service, id)
    if session.scalar(select(Incident.id).where(Incident.service_id == id).limit(1)):
        raise Conflict("The service has incidents")
    publish(session, Event(actor, "service.deleted", service, {"name": service.name}))
    session.delete(service)


def lock_by_name(session: Session, name: str) -> Service:
    """Finds the service, or registers it on its first alert. Locked, so its alerts are handled one by one."""
    session.execute(
        insert(Service)
        .values(name=name, status=ServiceStatus.UNKNOWN, description="", owner="", depends_on=[])
        .on_conflict_do_nothing()
    )
    return session.scalars(select(Service).where(Service.name == name).with_for_update()).one()


def check_health(session: Session, service: Service) -> HealthCheck:
    start = time.perf_counter()
    try:
        response = httpx.get(service.health_url, timeout=5)
        status = ServiceStatus.UP if response.is_success else ServiceStatus.DOWN
        detail = f"HTTP {response.status_code}"
    except httpx.HTTPError as error:
        status = ServiceStatus.DOWN
        detail = type(error).__name__
    check = HealthCheck(
        service_id=service.id,
        status=status,
        duration_ms=round((time.perf_counter() - start) * 1000),
        detail=detail,
    )
    session.add(check)
    if status != service.status:
        publish(session, Event(SYSTEM, "service.status_changed", service, {"from": service.status, "to": status}))
    service.status = status
    service.last_checked_at = datetime.now(UTC)
    session.flush()
    return check
