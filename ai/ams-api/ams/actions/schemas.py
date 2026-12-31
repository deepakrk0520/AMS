import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ams.actions.models import ActionKind, ActionStatus, Risk
from ams.incidents.schemas import Text, Title
from ams.remediation.models import RemediationStatus
from ams.text import VisibleText
from ams.users.models import Role


class ActionIn(BaseModel):
    kind: ActionKind = ActionKind.OTHER
    title: Title
    reason: Text
    target: str | None = Field(None, max_length=100)
    risk: Risk  # in the opinion of the AI


class Decision(BaseModel):
    status: Literal[ActionStatus.APPROVED, ActionStatus.REJECTED]
    comment: VisibleText = Field("", max_length=5000)


class IncidentTitle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str


class RemediationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    status: RemediationStatus
    detail: str
    finished_at: datetime | None


class ActionOut(ActionIn):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    incident: IncidentTitle
    ai_risk: Risk
    risk: Risk  # according to our rules
    score: int
    risk_reasons: list[str]
    approver: Role
    expires_at: datetime
    command: str | None
    remediation: RemediationOut | None
    status: ActionStatus
    decided_by: str | None
    decided_at: datetime | None
    comment: str
