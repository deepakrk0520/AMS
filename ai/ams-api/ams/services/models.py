import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ams.database import Base


class ServiceStatus(StrEnum):
    UNKNOWN = "UNKNOWN"  # never checked, or no health URL
    UP = "UP"
    DOWN = "DOWN"


class Service(Base):
    """A system that AMS watches, for example shopsphere-api."""

    __tablename__ = "services"

    name: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str] = mapped_column(default="")
    owner: Mapped[str] = mapped_column(default="")
    health_url: Mapped[str | None]
    # Names of the services that this one needs. The root cause analysis follows them (Phase 13).
    depends_on: Mapped[list[Any]] = mapped_column(default=list, server_default="[]")
    status: Mapped[ServiceStatus] = mapped_column(default=ServiceStatus.UNKNOWN)
    last_checked_at: Mapped[datetime | None]


class HealthCheck(Base):
    __tablename__ = "health_checks"

    service_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    status: Mapped[ServiceStatus]
    duration_ms: Mapped[int]
    detail: Mapped[str]
