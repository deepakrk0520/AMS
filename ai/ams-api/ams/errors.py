import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session


def get_or_404[T](session: Session, model: type[T], id: uuid.UUID, **options: Any) -> T:
    row = session.get(model, id, **options)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{model.__name__} {id} was not found")
    return row


def conflict(message: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, message)
