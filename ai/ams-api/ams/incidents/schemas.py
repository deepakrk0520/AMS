import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

from ams.incidents.models import AlertStatus, IncidentStatus, Severity

Title = Annotated[str, Field(min_length=1, max_length=200)]
Text = Annotated[str, Field(min_length=1, max_length=5000)]


class Reference(BaseModel):
    """Id and name of a service or a user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class IncidentCreate(BaseModel):
    title: Title
    description: str = Field("", max_length=5000)
    severity: Severity
    service_id: uuid.UUID


class IncidentUpdate(BaseModel):
    """Only the fields that are sent are changed. `assignee_id: null` removes the assignee."""

    title: Title = None
    description: str = Field(None, max_length=5000)
    severity: Severity = None
    assignee_id: uuid.UUID | None = None


class StatusChange(BaseModel):
    status: IncidentStatus
    comment: str = Field("", max_length=5000)


class Comment(BaseModel):
    text: Text


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    severity: Severity
    status: IncidentStatus
    service: Reference
    assignee: Reference | None
    created_at: datetime
    resolved_at: datetime | None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    severity: Severity
    status: AlertStatus
    summary: str
    labels: dict[str, Any]
    starts_at: datetime
    ends_at: datetime | None


class PossibleCause(BaseModel):
    cause: Text
    confidence: float = Field(ge=0, le=1)


class AnalysisIn(BaseModel):
    """The structure that ai-ams-architecture.md defines for the root cause analysis."""

    model: str = Field(min_length=1, max_length=100)
    summary: Text
    evidence: list[Text] = Field(max_length=50)
    possible_causes: list[PossibleCause] = Field(max_length=20)
    next_steps: list[Text] = Field(max_length=20)
    sources: list[Title] = Field([], max_length=20)


class AnalysisOut(AnalysisIn):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class IncidentDetails(IncidentOut):
    alerts: list[AlertOut]
    analyses: list[AnalysisOut]


# --- Alertmanager's webhook format, reduced to what AMS uses


class WebhookAlert(BaseModel):
    status: str
    fingerprint: str
    labels: dict[str, str]
    annotations: dict[str, str]
    startsAt: datetime
    endsAt: datetime


class AlertWebhook(BaseModel):
    alerts: list[WebhookAlert]
