"""Broken business rules. The services raise them and know nothing about HTTP; main.py turns them into answers."""

import uuid
from typing import Any

from sqlalchemy.orm import Session


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class Forbidden(Exception):
    """The role is right for the page, but not for this one object."""


def get_or_fail[T](session: Session, model: type[T], id: uuid.UUID, **options: Any) -> T:
    row = session.get(model, id, **options)
    if row is None:
        raise NotFound(f"{model.__name__} {id} was not found")
    return row
