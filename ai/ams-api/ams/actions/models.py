import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ams.database import Base
from ams.incidents.models import Incident
from ams.users.models import Role

if TYPE_CHECKING:
    from ams.remediation.models import Remediation


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ActionKind(StrEnum):
    """What is changed? The rules in policy.py depend on it."""

    RESTART = "RESTART"
    SCALE = "SCALE"
    ROLLBACK = "ROLLBACK"
    CONFIGURATION = "CONFIGURATION"
    DATA = "DATA"
    OTHER = "OTHER"


class ActionStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"  # nobody decided in time, or the incident is over
    BLOCKED = "BLOCKED"  # forbidden by policy.py. Nobody can approve it


class ProposedAction(Base):
    """Something the AI backend would like to do. A person decides. AMS itself never carries it out."""

    __tablename__ = "proposed_actions"

    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    # What the AI has written. Nothing changes these fields later, so people approve exactly what they have read.
    kind: Mapped[ActionKind]
    title: Mapped[str]
    reason: Mapped[str]
    target: Mapped[str | None]  # the service to be changed, if it is one
    ai_risk: Mapped[Risk]
    # What policy.py thinks of it.
    risk: Mapped[Risk]
    score: Mapped[int]
    risk_reasons: Mapped[list[Any]]
    approver: Mapped[Role]
    expires_at: Mapped[datetime]
    # What AMS runs after the approval (Phase 13). None: people do it themselves.
    command: Mapped[str | None]

    status: Mapped[ActionStatus] = mapped_column(default=ActionStatus.PENDING, index=True)
    decided_by: Mapped[str | None]
    decided_at: Mapped[datetime | None]
    comment: Mapped[str] = mapped_column(default="")

    incident: Mapped[Incident] = relationship(lazy="joined")
    remediation: Mapped[Remediation | None] = relationship(back_populates="action")
