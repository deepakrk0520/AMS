import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ams.database import Base
from ams.services.models import Service
from ams.users.models import User


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class IncidentStatus(StrEnum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


ACTIVE = (IncidentStatus.OPEN, IncidentStatus.INVESTIGATING)

ALLOWED_CHANGES = {
    IncidentStatus.OPEN: {IncidentStatus.INVESTIGATING, IncidentStatus.RESOLVED},
    IncidentStatus.INVESTIGATING: {IncidentStatus.RESOLVED},
    IncidentStatus.RESOLVED: {IncidentStatus.INVESTIGATING, IncidentStatus.CLOSED},
    IncidentStatus.CLOSED: set(),
}


class Incident(Base):
    __tablename__ = "incidents"

    title: Mapped[str]
    description: Mapped[str] = mapped_column(default="")
    severity: Mapped[Severity]
    status: Mapped[IncidentStatus] = mapped_column(default=IncidentStatus.OPEN, index=True)
    service_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("services.id"), index=True)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None]
    # Set when the reminder about an untouched critical incident has gone out.
    reminded_at: Mapped[datetime | None]

    service: Mapped[Service] = relationship(lazy="joined")
    assignee: Mapped[User | None] = relationship(lazy="joined")
    alerts: Mapped[list[Alert]] = relationship(back_populates="incident", order_by="Alert.starts_at")
    analyses: Mapped[list[Analysis]] = relationship(order_by="Analysis.id.desc()")
    ticket: Mapped[Ticket | None] = relationship(back_populates="incident")


class AlertStatus(StrEnum):
    FIRING = "FIRING"
    RESOLVED = "RESOLVED"


class Alert(Base):
    """One alert from Prometheus. Alertmanager's fingerprint names the alert, starts_at the occurrence."""

    __tablename__ = "alerts"

    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    fingerprint: Mapped[str] = mapped_column(index=True)
    name: Mapped[str]
    severity: Mapped[Severity]
    status: Mapped[AlertStatus]
    summary: Mapped[str]
    labels: Mapped[dict[str, Any]]
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime | None]

    incident: Mapped[Incident] = relationship(back_populates="alerts")


class Analysis(Base):
    """What the AI backend found out about an incident."""

    __tablename__ = "analyses"

    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    model: Mapped[str]
    summary: Mapped[str]
    evidence: Mapped[list[Any]]
    possible_causes: Mapped[list[Any]]
    next_steps: Mapped[list[Any]]
    # Titles of the runbooks and earlier incidents that were used (Phase 9).
    sources: Mapped[list[Any]] = mapped_column(server_default="[]")
    # From the root cause to the symptom, step by step (Phase 13).
    causal_chain: Mapped[list[Any]] = mapped_column(server_default="[]")
    # What the guardrails have noticed (Phase 12), for example an attack in a log line.
    warnings: Mapped[list[Any]] = mapped_column(server_default="[]")


class Ticket(Base):
    """The counterpart of an incident in ServiceNow (Phase 11)."""

    __tablename__ = "tickets"

    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), unique=True)
    external_id: Mapped[str]
    number: Mapped[str]  # what people call it, for example INC0010023
    # What both sides last agreed on. If the state over there is different, a person has changed it.
    state: Mapped[str]

    incident: Mapped[Incident] = relationship(back_populates="ticket")
