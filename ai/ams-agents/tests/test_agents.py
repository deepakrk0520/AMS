"""What is sent to OpenAI, what the tools do, and what happens with bad answers."""

import json

import pytest
from conftest import DIAGNOSIS, EVIDENCE, NOTHING, URL

from ams_ai import prompts
from ams_ai.adapters.openai_prices import PRICES, ModelName, cost
from ams_ai.agents.agent import MAX_MODEL_CALLS, MAX_TOOL_CALLS
from ams_ai.agents.tools import MCP_TOOLS, TOOLS_OF

LOGS = ("search_logs", {"container": "api", "text": "provider"})


def tool_results(openai, specialist="logs") -> list[str]:
    """What the tools have answered in the last request of a specialist."""
    last = openai.asked(specialist)[-1]
    return [str(item["output"]) for item in last["input"] if item.get("type") == "function_call_output"]


def test_the_request_contains_model_prompt_data_and_schema(client, openai):
    client.post(URL)
    request = openai.asked("logs")[0]
    assert request["model"] == "gpt-6.2-sol"
    assert request["reasoning"] == {"effort": "medium"}
    assert request["max_output_tokens"] == 16_000
    assert request["store"] is False
    assert json.dumps(prompts.load("collect_logs_v1"))[1:-1] in json.dumps(request)
    assert "PaymentProviderFailing" in json.dumps(request["input"])
    assert "Did not help" in json.dumps(request["input"])


def test_every_schema_is_strict(client, openai):
    """OpenAI refuses a strict schema with optional fields or without additionalProperties: false."""
    client.post(URL)
    for request in openai.requests:
        form = request["text"]["format"]
        assert form["strict"] is True
        for schema in [form["schema"], *form["schema"].get("$defs", {}).values()]:
            if schema["type"] == "object":
                assert schema["additionalProperties"] is False
                assert set(schema["required"]) == schema["properties"].keys()


def test_personal_data_is_not_sent(client, openai):
    client.post(URL)
    sent = json.dumps(openai.requests).lower()
    assert "omar" not in sent
    assert "provider did not answer" in sent  # the log line arrives ...
    assert "ada@example.com" not in sent  # ... without the address in it


def test_every_specialist_has_only_the_tools_of_the_own_subject(client, openai):
    client.post(URL)
    tools = {
        agent: {tool["name"] for tool in request.get("tools", [])}
        for agent, request in zip(openai.agents, openai.requests, strict=True)
    }
    own = {specialist: names | {"search_knowledge"} for specialist, names in TOOLS_OF.items()}
    assert tools == own | {"Diagnosis": set(), "Plan": set()}
    assert sum(len(names) for names in TOOLS_OF.values()) == len(MCP_TOOLS) == 12  # no tool has two owners


def test_the_tools_ask_prometheus_and_loki(client, openai, telemetry):
    openai.answers["metrics"] = [[("find_metrics", {"word": "payment"}), ("query_metric", {"promql": "up"})], NOTHING]
    openai.answers["logs"] = [[("list_containers", {}), LOGS], EVIDENCE]
    client.post(URL)
    names, values = tool_results(openai, "metrics")
    containers, lines = tool_results(openai, "logs")
    assert "shopsphere_payment_charge_seconds" in names and "redis_up" not in names
    assert "0.5" in values
    assert "redis" in containers
    assert "Provider did not answer" in lines


def test_a_specialist_can_search_the_knowledge_base(client, openai):
    openai.answers["logs"] = [[("search_knowledge", {"question": "Who charges cards?"})], EVIDENCE]
    client.post(URL)
    assert "Runbook: Payments" in tool_results(openai)[0]


def test_a_quotation_mark_cannot_change_the_query(client, openai, telemetry):
    openai.answers["logs"] = [[("search_logs", {"container": 'api"} or {x="', "text": 'a"b'})], EVIDENCE]
    client.post(URL)
    assert telemetry.requests[0].url.params["query"] == r'{service="api\"} or {x=\""} |~ "(?i)a\"b"'


@pytest.mark.parametrize("status, message", [(400, "parse error at char 5"), (500, "Go on without it")])
def test_the_agent_gets_to_know_problems_of_the_tools(client, openai, ams, telemetry, status, message):
    telemetry.error_status = status
    client.post(URL)
    assert message in tool_results(openai)[0]
    assert len(ams.results) == 1


def test_too_many_tool_calls_are_refused(client, openai, telemetry):
    questions = [("search_logs", {"container": "api", "text": str(number)}) for number in range(MAX_TOOL_CALLS + 1)]
    openai.answers["logs"] = [questions[:-1], questions[-1:], EVIDENCE]
    assert client.post(URL).status_code == 201
    assert len(telemetry.requests) == MAX_TOOL_CALLS


def test_the_same_question_is_answered_only_once(client, openai, telemetry):
    openai.answers["logs"] = [[LOGS, LOGS], [LOGS], EVIDENCE]
    assert client.post(URL).status_code == 201
    assert len(telemetry.requests) == 1
    assert ["already asked" in result for result in tool_results(openai)] == [False, True, True]


def test_an_agent_that_never_answers_is_stopped(client, openai, ams):
    openai.answers["logs"] = [[LOGS]]
    assert client.post(URL).status_code == 201
    asked = openai.asked("logs")
    assert [bool(request.get("tools")) for request in asked] == [True] * (MAX_MODEL_CALLS - 1) + [False]


def cut_off(openai):
    openai.status = "incomplete"
    openai.answers["Diagnosis"] = [json.dumps(DIAGNOSIS)[:50]]


def wrong_form(openai):
    openai.answers["Diagnosis"] = [DIAGNOSIS | {"possible_causes": [{"cause": "x", "confidence": 80}]}]


def empty(openai):
    openai.answers["Diagnosis"] = [""]


@pytest.mark.parametrize("problem", [cut_off, wrong_form, empty])
def test_unusable_answers_are_not_stored_but_counted(client, openai, ams, problem):
    problem(openai)
    before = cost_of_diagnosis(client)
    assert client.post(URL).status_code == 502
    assert ams.results == []
    assert cost_of_diagnosis(client) > before


def cost_of_diagnosis(client) -> float:
    prefix = 'ams_ai_cost_usd_total{agent="diagnose_incident_v5"'
    lines = client.get("/metrics").text.splitlines()
    return sum(float(line.split()[-1]) for line in lines if line.startswith(prefix))


def test_cost():
    assert cost(ModelName.SOL, 1_000_000, 100_000) == 3.0
    assert PRICES.keys() == set(ModelName)
