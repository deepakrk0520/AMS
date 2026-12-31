"""What is sent to OpenAI, and what happens with its answers."""

import json

import pytest
from conftest import ANALYSIS, INCIDENT_ID

from ams_ai.adapters.openai_prices import PRICES, ModelName, cost
from ams_ai.analyzer import PROMPT

URL = f"/api/v1/incidents/{INCIDENT_ID}/analyses"


def test_the_request_contains_prompt_data_and_schema(client, openai):
    client.post(URL)
    [request] = openai.requests
    assert request["model"] == "gpt-6.2-sol"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["store"] is False
    assert request["instructions"] == PROMPT.text

    data = json.loads(request["input"])
    assert data["alerts"][0]["name"] == "PaymentProviderFailing"
    assert data["timeline"][0]["details"] == {"text": "Customers are calling"}
    assert data["earlier_incidents"][0]["analyses"] == [{"summary": "Provider outage", "possible_causes": []}]

    form = request["text"]["format"]
    assert form["strict"] is True
    assert set(form["schema"]["required"]) == ANALYSIS.keys()


def test_names_and_addresses_of_people_are_not_sent(client, openai):
    client.post(URL)
    assert "omar" not in openai.requests[0]["input"].lower()


def cut_off(openai):
    openai.status = "incomplete"
    openai.text = openai.text[:50]


def refused(openai):
    openai.content_type = "refusal"


def wrong_form(openai):
    openai.text = json.dumps(ANALYSIS | {"possible_causes": [{"cause": "x", "confidence": 80}]})


@pytest.mark.parametrize("problem", [cut_off, refused, wrong_form])
def test_unusable_answers_are_not_stored(client, openai, ams, problem):
    problem(openai)
    assert client.post(URL).status_code == 502
    assert ams.analyses == []


def test_cost():
    assert cost(ModelName.SOL, 1_000_000, 100_000) == 3.0
    assert PRICES.keys() == set(ModelName)
