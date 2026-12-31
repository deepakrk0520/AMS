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


class StubAnalyzer:
    def __init__(self, incidents):
        self.incidents = incidents
        self.error = None
        self.calls = []

    async def analyse(self, id):
        self.calls.append(id)
        if self.error:
            raise self.error
        self.incidents.ids.remove(id)


@pytest.fixture
def incidents():
    return StubIncidents()


@pytest.fixture
def analyzer(incidents):
    return StubAnalyzer(incidents)


@pytest.fixture
def watcher(incidents, analyzer):
    return Watcher(incidents, analyzer, wait_seconds=60, pause_seconds=0)


def check(watcher):
    asyncio.run(watcher.check())


def test_waiting_incidents_are_analysed_once(watcher, analyzer):
    check(watcher)
    check(watcher)
    assert analyzer.calls == ["i1", "i2"]


def test_a_very_new_incident_has_to_wait(watcher, incidents, analyzer):
    incidents.created_at = datetime.now(UTC).isoformat()
    check(watcher)
    assert analyzer.calls == []


def test_an_incident_gets_three_attempts_and_does_not_stop_the_others(watcher, analyzer):
    analyzer.error = UnusableAnswer("nonsense")
    for _ in range(5):
        check(watcher)
    assert analyzer.calls == ["i1", "i2"] * 3


def test_an_outage_of_the_model_does_not_use_up_attempts(watcher, analyzer):
    analyzer.error = ModelUnavailable("down")
    for _ in range(5):
        with pytest.raises(ModelUnavailable):
            check(watcher)
    analyzer.calls.clear()
    analyzer.error = None
    check(watcher)
    assert analyzer.calls == ["i1", "i2"]


def test_the_watcher_survives_errors(watcher, incidents):
    errors = [AmsUnavailable("down"), ModelUnavailable("down"), asyncio.CancelledError()]

    async def fail():
        raise errors.pop(0)

    incidents.waiting = fail
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(watcher.run())
    assert errors == []
