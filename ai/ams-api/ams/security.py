"""Who is calling, and what are they allowed to do?"""

import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordBearer
from pwdlib import PasswordHash

from ams.config import settings
from ams.database import SessionDep
from ams.users.models import Role, User

ALGORITHM = "HS256"
ISSUER = "ams-api"

passwords = PasswordHash.recommended()

# --- People: email and password, then a token


def hash_password(password: str) -> str:
    return passwords.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return passwords.verify(password, password_hash)


def create_token(user: User) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.access_token_minutes)
    claims = {"iss": ISSUER, "sub": str(user.id), "exp": expires, "ver": user.token_version}
    return jwt.encode(claims, settings.jwt_secret, ALGORITHM)


def get_current_user(
    session: SessionDep, token: Annotated[str, Depends(OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login"))]
) -> User:
    """Reads the user from the database each time, so a logout or a changed role counts at once."""
    try:
        claims = jwt.decode(token, settings.jwt_secret, [ALGORITHM], issuer=ISSUER, options={"require": ["exp", "sub"]})
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid or expired token") from None
    user = session.get(User, claims["sub"])
    if user is None or not user.active or claims.get("ver") != user.token_version:
        raise unauthorized("Invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require(*roles: Role) -> Callable[[User], User]:
    def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role does not allow this")
        return user

    return check


Operator = Annotated[User, Depends(require(Role.OPERATOR, Role.ADMIN))]
Admin = Annotated[User, Depends(require(Role.ADMIN))]

# --- Programs: a fixed key


def verify_alertmanager(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(HTTPBearer(scheme_name="Alertmanager"))],
) -> None:
    if not secrets.compare_digest(credentials.credentials.encode(), settings.alert_webhook_token.encode()):
        raise unauthorized("Invalid token")


def verify_monitoring(
    credentials: Annotated[HTTPAuthorizationCredentials, Security(HTTPBearer(scheme_name="Monitoring"))],
) -> None:
    expected = settings.monitoring_token
    if not expected or not secrets.compare_digest(credentials.credentials.encode(), expected.encode()):
        raise unauthorized("Invalid token")


def verify_ai_backend(
    key: Annotated[str, Security(APIKeyHeader(name="X-API-Key", scheme_name="AI backend"))],
) -> None:
    if not secrets.compare_digest(key.encode(), settings.ai_api_key.encode()):
        raise unauthorized("Invalid API key")


def unauthorized(message: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"})
