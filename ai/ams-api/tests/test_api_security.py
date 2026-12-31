"""Asks every endpoint that exists, so a new endpoint without protection makes these tests fail."""

import re

import pytest

from ams.main import app

PUBLIC = {"GET /health", "POST /auth/login"}
OWN_THINGS = {"POST /auth/logout", "POST /notifications/read"}
ENDPOINTS = [
    f"{method.upper()} {path.removeprefix('/api/v1')}"
    for path, methods in app.openapi()["paths"].items()
    if path.startswith("/api/")
    for method in methods
]


def call(client, endpoint):
    method, path = endpoint.split()
    # Without a body: whoever may not call an endpoint must not learn what it expects.
    return client.request(method, re.sub(r"{\w+}", "00000000-0000-0000-0000-000000000000", path.lstrip("/")))


@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if e not in PUBLIC])
def test_every_endpoint_needs_a_token_or_key(anonymous, endpoint):
    assert call(anonymous, endpoint).status_code == 401


@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if not e.startswith("GET") and e not in PUBLIC | OWN_THINGS])
def test_viewers_change_nothing(viewer, endpoint):
    assert call(viewer, endpoint).status_code in (401, 403)


@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if e not in PUBLIC])
def test_the_key_of_the_ai_opens_only_its_own_endpoints(ai, endpoint):
    status = call(ai, endpoint).status_code
    assert (status != 401) == endpoint.split()[1].startswith("/ai/")
