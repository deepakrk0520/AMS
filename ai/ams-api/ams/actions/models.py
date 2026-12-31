import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ams.database import Base
from ams.incidents.models import Incident


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ActionStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ProposedAction(Base):
    """Something the AI backend would like to do. A person decides. AMS itself never carries it out."""

    __tablename__ = "proposed_actions"

    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    title: Mapped[str]
    reason: Mapped[str]
    risk: Mapped[Risk]
    status: Mapped[ActionStatus] = mapped_column(default=ActionStatus.PENDING, index=True)
    decided_by: Mapped[str | None]
    decided_at: Mapped[datetime | None]
    comment: Mapped[str] = mapped_column(default="")

    incident: Mapped[Incident] = relationship(lazy="joined")
