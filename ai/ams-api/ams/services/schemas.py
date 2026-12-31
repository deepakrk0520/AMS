import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from ams.services.models import ServiceStatus

Name = Annotated[str, Field(min_length=1, max_length=100)]


class ServiceIn(BaseModel):
    """`name` must equal the label `service` of the alerts, so that both are matched."""

    name: Name
    description: str = Field("", max_length=1000)
    owner: str = Field("", max_length=100)
    health_url: HttpUrl | None = None
    depends_on: list[Name] = Field([], max_length=20)


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str
    owner: str
    health_url: str | None
    depends_on: list[str]
    status: ServiceStatus
    last_checked_at: datetime | None


class HealthCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    created_at: datetime
    status: ServiceStatus
    duration_ms: int
    detail: str
