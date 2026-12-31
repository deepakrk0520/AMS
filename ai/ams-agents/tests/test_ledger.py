"""The costs, with a real PostgreSQL."""

import asyncio

import pytest
from conftest import INCIDENT_ID, URL

from ams_ai.adapters.database import open_database
from ams_ai.domain import Usage
from ams_ai.ledger import INCIDENT


def test_costs_survive_a_restart_and_are_reported_per_day_agent_and_incident(url):
    async def spend():
        async with open_database(url, embeddings=None) as (_, _, ledger):
            for incident, agent, dollars in [("i1", "evidence", 0.5), ("i1", "evidence", 0.25), ("i2", "plan", 0.1)]:
                INCIDENT.set(incident)
                await ledger.add(agent, "sol", Usage(1000, 100, dollars))

    async def read():
        async with open_database(url, embeddings=None) as (_, _, ledger):
            return await ledger.spent_today(), await ledger.report()

    asyncio.run(spend())
    spent, report = asyncio.run(read())
    assert spent == pytest.approx(0.85)
    [day] = report["days"]
    assert (day["investigations"], day["questions"], day["input_tokens"], day["cost_usd"]) == (2, 3, 3000, 0.85)
    assert [(row["agent"], row["cost_usd"]) for row in report["agents"]] == [("evidence", 0.75), ("plan", 0.1)]
    assert [row["incident_id"] for row in report["most_expensive"]] == ["i1", "i2"]


def test_the_running_investigation_is_known_to_the_ledger(client, ledger):
    assert client.post(URL).status_code == 201
    assert {incident for incident, _, _ in ledger.entries} == {INCIDENT_ID}
