import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.audit.service import audit
from ams.errors import conflict, get_or_404
from ams.security import hash_password
from ams.users.models import User
from ams.users.schemas import UserCreate, UserUpdate


def find_by_email(session: Session, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email))


def create_user(session: Session, actor: str, data: UserCreate) -> User:
    if find_by_email(session, data.email):
        raise conflict("Email is already registered")
    user = User(email=data.email, name=data.name, password_hash=hash_password(data.password), role=data.role)
    session.add(user)
    session.flush()
    audit(session, actor, "user.created", user, {"email": user.email, "role": user.role})
    return user


def update_user(session: Session, actor: User, id: uuid.UUID, data: UserUpdate) -> User:
    if actor.id == id:
        raise conflict("You cannot change your own role or access")
    user = get_or_404(session, User, id)
    changes = data.model_dump(exclude_none=True)
    for field, value in changes.items():
        setattr(user, field, value)
    audit(session, actor.email, "user.updated", user, changes)
    return user
