import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import ForeignKey, Index, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ams.database import Base
from ams.incidents.models import Incident


class DeliveryStatus(StrEnum):
    PENDING = "PENDING"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"  # given up; an admin can start it again


class Delivery(Base):
    """A message that has to reach another system. Saved together with the change it reports (Transactional Outbox)."""

    __tablename__ = "deliveries"
    __table_args__ = (Index("ix_deliveries_pending", "channel", "id", postgresql_where="status = 'PENDING'"),)

    channel: Mapped[str]
    incident_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    event: Mapped[str]
    message: Mapped[dict[str, Any]]
    status: Mapped[DeliveryStatus] = mapped_column(default=DeliveryStatus.PENDING, index=True)
    attempts: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(server_default=func.now())
    error: Mapped[str] = mapped_column(default="")

    incident: Mapped[Incident] = relationship(lazy="joined")
