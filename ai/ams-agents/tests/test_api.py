import time

import pytest
from conftest import AI_KEY, ANALYSIS, INCIDENT_ID
from fastapi.testclient import TestClient

URL = f"/api/v1/incidents/{INCIDENT_ID}/analyses"


def test_an_incident_is_analysed_and_stored(client, ams):
    assert client.post(URL).status_code == 201
    assert ams.analyses == [{"model": "gpt-6.2-sol, analyse_incident_v1", **ANALYSIS}]
    assert ams.keys == {AI_KEY}


def test_the_key_is_needed(app, client, openai):
    assert client.post(URL, headers={"X-API-Key": "wrong"}).status_code == 401
    assert TestClient(app).post(URL).status_code == 401
    assert openai.requests == []


def test_an_unknown_incident_costs_nothing(client, openai):
    assert client.post("/api/v1/incidents/00000000-0000-0000-0000-000000000000/analyses").status_code == 404
    assert openai.requests == []


@pytest.mark.parametrize("error_status, expected", [(400, 502), (401, 503), (429, 503), (500, 503)])
def test_errors_of_openai_are_not_passed_on(client, openai, ams, error_status, expected):
    openai.error_status = error_status
    response = client.post(URL)
    assert response.status_code == expected
    assert "secret" not in response.text
    assert ams.analyses == []


def test_an_outage_of_ams(client, ams):
    ams.error_status = 500
    assert client.post(URL).status_code == 503


def test_a_running_service_analyses_by_itself(app, ams):
    with TestClient(app) as running:
        end = time.monotonic() + 5
        while not ams.analyses and time.monotonic() < end:
            assert running.get("/api/v1/health").json() == {"status": "UP"}
    assert len(ams.analyses) == 1


def test_metrics_show_tokens_and_cost(client):
    client.post(URL)
    metrics = client.get("/metrics").text
    assert 'ams_ai_questions_total{model="gpt-6.2-sol",outcome="answered"}' in metrics
    assert "ams_ai_cost_usd_total" in metrics
