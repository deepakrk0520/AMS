"""How AMS proves its identity to other systems."""

import base64
import hashlib
import hmac
import time
from collections.abc import Generator

import httpx


class ClientCredentials(httpx.Auth):
    """OAuth 2.0 for programs: exchanges id and secret for a token, and uses the token until it expires."""

    requires_response_body = True

    def __init__(self, token_url: str, client_id: str, client_secret: str) -> None:
        self.token_request = httpx.Request(
            "POST",
            token_url,
            data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret},
        )
        self.token = ""
        self.expires_at = 0.0

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response]:
        if time.monotonic() >= self.expires_at:
            yield from self.fetch_token()
        request.headers["Authorization"] = f"Bearer {self.token}"
        response = yield request
        if response.status_code == 401:  # the token was withdrawn before its time
            yield from self.fetch_token()
            request.headers["Authorization"] = f"Bearer {self.token}"
            yield request

    def fetch_token(self) -> Generator[httpx.Request, httpx.Response]:
        response = yield self.token_request
        response.raise_for_status()
        answer = response.json()
        self.token = answer["access_token"]
        self.expires_at = time.monotonic() + answer["expires_in"] - 30


def sign(secret: str, message_id: str, timestamp: int, body: bytes) -> str:
    """The signature of the open standard "Standard Webhooks". The receiver can check who sent the message, that nobody
    has changed it, and that it is not an old one sent again."""
    key = base64.b64decode(secret.removeprefix("whsec_"))
    digest = hmac.digest(key, f"{message_id}.{timestamp}.".encode() + body, hashlib.sha256)
    return "v1," + base64.b64encode(digest).decode()
