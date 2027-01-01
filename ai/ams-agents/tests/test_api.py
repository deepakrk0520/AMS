import time

import pytest
from conftest import AI_KEY, INCIDENT_ID, URL


def test_the_key_is_needed(client, openai, ams):
    assert client.post(URL, headers={"X-API-Key": "wrong"}).status_code == 401
    assert openai.requests == []
    client.post(URL)
    assert ams.keys == {AI_KEY}


def test_an_unknown_incident_costs_nothing(client, openai):
    assert client.post("/api/v1/incidents/00000000-0000-0000-0000-000000000000/analyses").status_code == 404
    assert openai.requests == []


@pytest.mark.parametrize("error_status, expected", [(400, 502), (401, 503), (429, 503), (500, 503)])
def test_errors_of_openai_are_not_passed_on(client, openai, ams, error_status, expected):
    openai.answers["Diagnosis"] = [error_status]
    response = client.post(URL)
    assert response.status_code == expected
    assert "secret" not in response.text
    assert ams.results == []


def test_the_same_incident_is_not_investigated_twice_at_once(client, openai):
    client.app.state.investigator.running.add(INCIDENT_ID)
    assert client.post(URL).status_code == 409
    assert openai.requests == []


def test_a_running_service_investigates_by_itself(start_app, ams):
    with start_app(wait_seconds=0) as running:
        end = time.monotonic() + 5
        while not ams.results and time.monotonic() < end:
            assert running.get("/api/v1/health").json() == {"status": "UP"}
    assert len(ams.results) == 1


def test_metrics_show_tokens_and_cost_of_each_agent(client):
    client.post(URL)
    metrics = client.get("/metrics").text
    assert 'ams_ai_questions_total{agent="plan_resolution_v4",model="gpt-6.2-sol",outcome="answered"}' in metrics
    assert "ams_ai_cost_usd_total" in metrics
