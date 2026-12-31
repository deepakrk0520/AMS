"""The only door for the AI backend. It can read incidents, add analyses and propose actions, and nothing else."""

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from ams.actions import service as actions
from ams.actions.schemas import ActionIn, ActionOut
from ams.audit.schemas import AuditLogOut
from ams.database import SessionDep
from ams.errors import get_or_fail
from ams.incidents import rca, service
from ams.incidents.models import Incident
from ams.incidents.schemas import AnalysisIn, AnalysisOut, IncidentDetails, IncidentOut, RootCauseHints
from ams.remediation import service as remediation
from ams.security import verify_ai_backend
from ams.services.models import HealthCheck
from ams.services.schemas import HealthCheckOut, ServiceOut

router = APIRouter(prefix="/ai/incidents", tags=["AI backend"], dependencies=[Depends(verify_ai_backend)])


class IncidentContext(BaseModel):
    """Everything AMS knows about an incident, in one answer."""

    model_config = ConfigDict(from_attributes=True)

    incident: IncidentDetails
    service: ServiceOut
    health_checks: list[HealthCheckOut]
    timeline: list[AuditLogOut]
    earlier_incidents: list[IncidentDetails]
    earlier_decisions: list[ActionOut]
    root_cause_hints: RootCauseHints
    runnable_actions: list[dict[str, Any]]


class FinishedIncident(IncidentDetails):
    """An incident of the past, with what people did and wrote."""

    notes: list[str]
    decisions: list[ActionOut]


class InvestigationIn(BaseModel):
    """The result of an investigation (Phase 8)."""

    analysis: AnalysisIn
    actions: list[ActionIn] = Field(max_length=5)


@router.get("", response_model=list[IncidentOut])
def list_waiting(session: SessionDep):
    """Active incidents without an analysis, oldest first."""
    return service.waiting_for_analysis(session)


@router.get("/finished", response_model=list[FinishedIncident])
def list_finished(session: SessionDep):
    """Experience for the knowledge base (Phase 9). Newest first, 200 at most."""
    incidents = service.finished_incidents(session)
    ids = [incident.id for incident in incidents]
    notes, decisions = service.notes(session, ids), actions.decisions(session, ids, limit=1000)
    return [
        {
            **IncidentDetails.model_validate(incident).model_dump(),
            "notes": notes[incident.id],
            "decisions": [action for action in decisions if action.incident_id == incident.id],
        }
        for incident in incidents
    ]


@router.get("/{id}/context", response_model=IncidentContext)
def get_context(session: SessionDep, id: uuid.UUID):
    incident = get_or_fail(session, Incident, id)
    checks = select(HealthCheck).where(HealthCheck.service_id == incident.service_id)
    earlier = service.earlier_incidents(session, incident)
    return {
        "incident": incident,
        "service": incident.service,
        "health_checks": session.scalars(checks.order_by(HealthCheck.id.desc()).limit(10)).all(),
        "timeline": service.timeline(session, id),
        "earlier_incidents": earlier,
        "earlier_decisions": actions.decisions(session, [incident.id for incident in earlier]),
        "root_cause_hints": {"suspects": rca.suspects(session, incident), "pattern": rca.pattern(session, incident)},
        "runnable_actions": remediation.recommend(session, incident),
    }


@router.post("/{id}/investigation", response_model=AnalysisOut, status_code=201)
def add_investigation(session: SessionDep, id: uuid.UUID, data: InvestigationIn):
    """An analysis together with the proposed actions: all or nothing."""
    analysis = service.add_analysis(session, id, data.analysis)
    for action in data.actions:
        actions.propose(session, id, action)
    return analysis


@router.post("/{id}/analyses", response_model=AnalysisOut, status_code=201)
def add_analysis(session: SessionDep, id: uuid.UUID, data: AnalysisIn):
    return service.add_analysis(session, id, data)


@router.post("/{id}/actions", response_model=ActionOut, status_code=201)
def propose_action(session: SessionDep, id: uuid.UUID, data: ActionIn):
    """A person has to approve or reject it."""
    return actions.propose(session, id, data)
