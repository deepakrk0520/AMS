import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from ams.database import SessionDep
from ams.pagination import Page, Paging, paginate
from ams.redis_client import redis
from ams.security import Admin, CurrentUser, create_token, hash_password, unauthorized, verify_password
from ams.users import service
from ams.users.models import User
from ams.users.schemas import Token, UserCreate, UserOut, UserUpdate

router = APIRouter()

MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 60
# Checked for unknown emails, so that they take as long as known ones and cannot be told apart.
UNKNOWN_USER_HASH = hash_password("nobody has this password")


@router.post("/auth/login", tags=["Authentication"])
def login(session: SessionDep, form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    """The field `username` takes the email address. That name is part of the OAuth2 standard."""
    email = form.username.strip().lower()
    failures = f"failed-logins:{email}"
    if int(redis.get(failures) or 0) >= MAX_FAILED_LOGINS:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed logins, try again in a minute")

    user = service.find_by_email(session, email)
    correct = verify_password(form.password, user.password_hash if user else UNKNOWN_USER_HASH)
    if not correct or not user or not user.active:
        redis.incr(failures)
        redis.expire(failures, LOCK_SECONDS)
        raise unauthorized("Wrong email or password")
    redis.delete(failures)
    return Token(access_token=create_token(user))


@router.post("/auth/logout", tags=["Authentication"], status_code=204)
def logout(session: SessionDep, user: CurrentUser) -> None:
    """Ends all sessions of this user, on every device."""
    user.token_version += 1


@router.get("/auth/me", tags=["Authentication"], response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.get("/users", tags=["Users"], response_model=Page[UserOut])
def list_users(session: SessionDep, admin: Admin, paging: Paging):
    return paginate(session, select(User).order_by(User.email), paging)


@router.post("/users", tags=["Users"], response_model=UserOut, status_code=201)
def create_user(session: SessionDep, admin: Admin, data: UserCreate):
    return service.create_user(session, admin.email, data)


@router.patch("/users/{id}", tags=["Users"], response_model=UserOut)
def update_user(session: SessionDep, admin: Admin, id: uuid.UUID, data: UserUpdate):
    return service.update_user(session, admin, id, data)
