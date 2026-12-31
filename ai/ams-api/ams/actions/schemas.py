import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ams.actions.models import ActionStatus, Risk
from ams.incidents.schemas import Text, Title


class ActionIn(BaseModel):
    title: Title
    reason: Text
    risk: Risk


class Decision(BaseModel):
    status: Literal[ActionStatus.APPROVED, ActionStatus.REJECTED]
    comment: str = Field("", max_length=5000)


class IncidentTitle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str


class ActionOut(ActionIn):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    incident: IncidentTitle
    status: ActionStatus
    decided_by: str | None
    decided_at: datetime | None
    comment: str
