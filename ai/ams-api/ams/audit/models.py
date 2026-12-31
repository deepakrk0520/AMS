import uuid
from typing import Any

from sqlalchemy.orm import Mapped, mapped_column

from ams.database import Base


class AuditLog(Base):
    """Who did what, and to which object. A database trigger refuses changes to these rows."""

    __tablename__ = "audit_logs"

    actor: Mapped[str] = mapped_column(index=True)
    action: Mapped[str]
    entity_id: Mapped[uuid.UUID] = mapped_column(index=True)
    details: Mapped[dict[str, Any]]
