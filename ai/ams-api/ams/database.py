import enum
import uuid
from collections.abc import Iterator
from datetime import datetime
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy import DateTime, Enum, MetaData, create_engine, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from ams.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    """Every table has an id and a creation time. The map says how Python types are stored."""

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[Any]: JSONB,
        enum.StrEnum: Enum(enum.StrEnum, native_enum=False, length=30),
    }

    # Version 7 ids start with the time, so sorting by id also sorts by age.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid7)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


def get_session() -> Iterator[Session]:
    """One transaction per request: saved if the request succeeds, undone if it fails."""
    with SessionLocal.begin() as session:
        yield session


# scope="function" saves before the response is sent, so a client never sees unsaved data.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]
