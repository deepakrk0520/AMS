from enum import StrEnum

from sqlalchemy.orm import Mapped, mapped_column

from ams.database import Base


class Role(StrEnum):
    VIEWER = "VIEWER"  # reads everything except users and audit logs
    OPERATOR = "OPERATOR"  # also works on incidents
    ADMIN = "ADMIN"  # also manages users and services


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    password_hash: Mapped[str]
    role: Mapped[Role]
    active: Mapped[bool] = mapped_column(default=True)
    token_version: Mapped[int] = mapped_column(default=0)  # logging out raises it, and all earlier tokens end
