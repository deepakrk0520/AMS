"""The core without any network: the ports are implemented by two small stubs."""

import asyncio
from datetime import UTC, datetime

import pytest

from ams_ai.domain import AmsUnavailable, ModelUnavailable, UnusableAnswer
from ams_ai.watcher import Watcher


class StubIncidents:
    def __init__(self):
        self.created_at = "2026-12-01T10:00:00Z"
        self.ids = ["i1", "i2"]

    async def waiting(self):
        return [{"id": id, "created_at": self.created_at} for id in self.ids]


class StubInvestigator:
    def __init__(self, incidents):
        self.incidents = incidents
        self.error = None
        self.calls = []
        self.forgotten = []

    async def investigate(self, id):
        self.calls.append(id)
        if self.error:
            raise self.error
        self.incidents.ids.remove(id)

    async def forget(self, id):
        self.forgotten.append(id)


@pytest.fixture
def incidents():
    return StubIncidents()


@pytest.fixture
def investigator(incidents):
    return StubInvestigator(incidents)


@pytest.fixture
def watcher(incidents, investigator):
    return Watcher(incidents, investigator, wait_seconds=60, pause_seconds=0)


def check(watcher):
    asyncio.run(watcher.check())


def test_waiting_incidents_are_investigated_once(watcher, investigator):
    check(watcher)
    check(watcher)
    assert investigator.calls == ["i1", "i2"]


def test_a_very_new_incident_has_to_wait(watcher, incidents, investigator):
    incidents.created_at = datetime.now(UTC).isoformat()
    check(watcher)
    assert investigator.calls == []


def test_an_incident_gets_three_attempts_and_does_not_stop_the_others(watcher, investigator):
    investigator.error = UnusableAnswer("nonsense")
    for _ in range(5):
        check(watcher)
    assert investigator.calls == ["i1", "i2"] * 3
    assert investigator.forgotten == ["i1", "i2"]


def test_an_outage_of_the_model_does_not_use_up_attempts(watcher, investigator):
    investigator.error = ModelUnavailable("down")
    for _ in range(5):
        with pytest.raises(ModelUnavailable):
            check(watcher)
    investigator.calls.clear()
    investigator.error = None
    check(watcher)
    assert investigator.calls == ["i1", "i2"]


def test_the_watcher_survives_errors(watcher, incidents):
    errors = [AmsUnavailable("down"), ModelUnavailable("down"), asyncio.CancelledError()]

    async def fail():
        raise errors.pop(0)

    incidents.waiting = fail
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(watcher.run())
    assert errors == []
