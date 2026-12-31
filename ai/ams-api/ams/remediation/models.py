import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ams.actions.models import ActionKind, ProposedAction
from ams.database import Base


class RemediationStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    ROLLING_BACK = "ROLLING_BACK"
    # --- finished
    SUCCEEDED = "SUCCEEDED"  # the problem is gone
    ROLLED_BACK = "ROLLED_BACK"  # it did not help, and everything is as before
    FAILED = "FAILED"  # it did not help, and a person has to look
    ABORTED = "ABORTED"  # nothing was changed


UNFINISHED = (
    RemediationStatus.QUEUED,
    RemediationStatus.RUNNING,
    RemediationStatus.VERIFYING,
    RemediationStatus.ROLLING_BACK,
)


class Remediation(Base):
    """One approved action on its way. Saved after each step, so it goes on after a restart of the worker (Saga)."""

    __tablename__ = "remediations"

    action_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proposed_actions.id"), unique=True)
    kind: Mapped[ActionKind]
    target: Mapped[str] = mapped_column(index=True)
    status: Mapped[RemediationStatus] = mapped_column(default=RemediationStatus.QUEUED, index=True)
    status_since: Mapped[datetime]
    before: Mapped[dict[str, Any]] = mapped_column(default=dict)  # for going back (Memento)
    detail: Mapped[str] = mapped_column(default="")
    finished_at: Mapped[datetime | None]

    action: Mapped[ProposedAction] = relationship(lazy="joined", back_populates="remediation")
