"""Requests to other systems, and what their errors mean for us."""

import httpx


class DeliveryError(Exception):
    """The message has not arrived."""


class TemporaryError(DeliveryError):
    """The same message can succeed later."""

    def __init__(self, reason: str, retry_after: int = 0) -> None:
        super().__init__(reason)
        self.retry_after = retry_after


class PermanentError(DeliveryError):
    """The message itself is refused. Repeating it would not help."""


# 401 and 403 are here because the message is fine: it succeeds once somebody has corrected the access.
TEMPORARY = {401, 403, 408, 425, 429}


def call(http: httpx.Client, method: str, url: str, **options) -> httpx.Response:
    try:
        response = http.request(method, url, **options)
    except httpx.HTTPError as error:
        # Only the type: the text can contain the address, and some addresses are secret.
        raise TemporaryError(type(error).__name__) from None
    if response.is_success:
        return response
    if response.status_code in TEMPORARY or response.is_server_error:
        seconds = response.headers.get("Retry-After", "")
        raise TemporaryError(f"HTTP {response.status_code}", int(seconds) if seconds.isdecimal() else 0)
    raise PermanentError(f"HTTP {response.status_code}")
