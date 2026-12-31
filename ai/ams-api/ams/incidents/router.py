import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select

from ams.audit.schemas import AuditLogOut
from ams.database import SessionDep
from ams.errors import get_or_fail
from ams.events import MONITORING
from ams.incidents import alerts, rca, service
from ams.incidents.models import Incident, IncidentStatus, Severity
from ams.incidents.schemas import (
    AlertWebhook,
    Comment,
    IncidentCreate,
    IncidentDetails,
    IncidentOut,
    IncidentUpdate,
    MonitoringEvent,
    RootCauseHints,
    StatusChange,
)
from ams.pagination import Page, Paging, paginate
from ams.security import Operator, get_current_user, verify_alertmanager, verify_monitoring

router = APIRouter(prefix="/incidents", tags=["Incidents"], dependencies=[Depends(get_current_user)])
monitoring_router = APIRouter(prefix="/monitoring", tags=["Alerts"], dependencies=[Depends(verify_monitoring)])
webhook_router = APIRouter(prefix="/alerts", tags=["Alerts"], dependencies=[Depends(verify_alertmanager)])


@router.get("", response_model=Page[IncidentOut])
def list_incidents(
    session: SessionDep,
    paging: Paging,
    status: IncidentStatus | None = None,
    severity: Severity | None = None,
    service_id: uuid.UUID | None = None,
    assignee_id: uuid.UUID | None = None,
):
    """Newest first."""
    filters = {"status": status, "severity": severity, "service_id": service_id, "assignee_id": assignee_id}
    query = select(Incident).filter_by(**{name: value for name, value in filters.items() if value})
    return paginate(session, query.order_by(Incident.id.desc()), paging)


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(session: SessionDep, operator: Operator, data: IncidentCreate):
    return service.create_incident(session, operator.email, data)


@router.get("/{id}", response_model=IncidentDetails)
def get_incident(session: SessionDep, id: uuid.UUID):
    """With its alerts and the analyses of the AI backend."""
    return get_or_fail(session, Incident, id)


@router.get("/{id}/root-cause", response_model=RootCauseHints)
def get_root_cause_hints(session: SessionDep, id: uuid.UUID):
    """What time, dependencies and history say about the cause. Without AI."""
    incident = get_or_fail(session, Incident, id)
    return {"suspects": rca.suspects(session, incident), "pattern": rca.pattern(session, incident)}


@router.patch("/{id}", response_model=IncidentOut)
def update_incident(session: SessionDep, operator: Operator, id: uuid.UUID, data: IncidentUpdate):
    return service.update_incident(session, operator.email, id, data)


@router.post("/{id}/status", response_model=IncidentOut)
def change_status(session: SessionDep, operator: Operator, id: uuid.UUID, data: StatusChange):
    return service.change_status(session, operator.email, id, data.status, data.comment)


@router.post("/{id}/comments", status_code=204)
def add_comment(session: SessionDep, operator: Operator, id: uuid.UUID, data: Comment) -> None:
    service.add_comment(session, operator.email, id, data.text)


@router.get("/{id}/timeline", response_model=list[AuditLogOut])
def get_timeline(session: SessionDep, id: uuid.UUID):
    return service.timeline(session, id)


@webhook_router.post("/webhook", status_code=204)
def receive_alerts(session: SessionDep, webhook: AlertWebhook) -> None:
    """Called by Alertmanager."""
    for alert in webhook.alerts:
        alerts.receive(session, alert)


@monitoring_router.post("/grafana", status_code=204)
def receive_grafana_alerts(session: SessionDep, webhook: AlertWebhook) -> None:
    """Called by a Grafana contact point of the type "webhook". Its alerts look like those of Alertmanager."""
    for alert in webhook.alerts:
        alerts.receive(session, alert, MONITORING)


@monitoring_router.post("/events", status_code=204)
def receive_monitoring_event(session: SessionDep, event: MonitoringEvent) -> None:
    """For all other monitoring systems, and for scripts."""
    alerts.receive(session, event.to_alert(), MONITORING)
