"""The way of an investigation through the graph."""

import json

from conftest import DIAGNOSIS, EVIDENCE, INCIDENT_ID, PLAN, URL

UNSURE = DIAGNOSIS | {
    "possible_causes": [{"cause": "Something with payments", "confidence": 0.4}],
    "open_questions": ["Does the provider answer?"],
}


def question(request) -> dict:
    """The data that an agent has received."""
    [message] = [item for item in request["input"] if item.get("role") == "user"]
    return json.loads(message["content"])


def is_remembered(memory) -> bool:
    return memory.get({"configurable": {"thread_id": INCIDENT_ID}}) is not None


def test_three_agents_work_one_after_the_other(client, openai, ams, memory):
    assert client.post(URL).status_code == 201
    assert openai.agents == ["Evidence", "Evidence", "Diagnosis", "Plan"]
    [result] = ams.results
    assert result == {
        "analysis": {
            "model": "gpt-6.2-sol, investigation_v5",
            "summary": DIAGNOSIS["summary"],
            "evidence": ["The provider does not answer since 10:00 (Source: logs of api)"],
            "possible_causes": DIAGNOSIS["possible_causes"],
            "causal_chain": DIAGNOSIS["causal_chain"],
            "next_steps": PLAN["next_steps"],
            "sources": ["Runbook: Payments", "Incident: Outage"],
            "warnings": [],
        },
        "actions": PLAN["actions"],
    }
    assert not is_remembered(memory)


def test_an_unsure_diagnosis_leads_to_one_more_round(client, openai, ams):
    second = {"findings": [{"fact": "The provider is down", "source": "metric"}]}
    openai.answers |= {
        "Evidence": [EVIDENCE, second],
        "Diagnosis": [UNSURE, DIAGNOSIS | {"supporting_findings": [2]}],
    }
    client.post(URL)
    assert openai.agents == ["Evidence", "Diagnosis", "Evidence", "Diagnosis", "Plan"]
    assert question(openai.requests[2])["open_questions"] == ["Does the provider answer?"]
    assert len(question(openai.requests[3])["findings"]) == 2
    assert ams.results[0]["analysis"]["evidence"] == ["The provider is down (Source: metric)"]


def test_the_rounds_end_even_if_the_diagnosis_stays_unsure(client, openai, ams):
    openai.answers |= {"Evidence": [EVIDENCE], "Diagnosis": [UNSURE]}
    client.post(URL)
    assert openai.agents == ["Evidence", "Diagnosis"] * 2 + ["Plan"]
    assert ams.results[0]["analysis"]["possible_causes"][0]["confidence"] == 0.4


def test_a_finding_that_does_not_exist_is_left_out(client, openai, ams):
    openai.answers["Diagnosis"] = [DIAGNOSIS | {"supporting_findings": [1, 99]}]
    client.post(URL)
    assert len(ams.results[0]["analysis"]["evidence"]) == 1


def test_after_a_restart_the_investigation_goes_on_where_it_stopped(start_app, openai, ams, memory):
    openai.answers["Plan"] = [500, PLAN]
    with start_app(wait_seconds=10**9) as client:
        assert client.post(URL).status_code == 503
    assert is_remembered(memory)
    openai.requests.clear()

    with start_app(wait_seconds=10**9) as client:
        assert client.post(URL).status_code == 201
    assert openai.agents == ["Plan"]  # evidence and diagnosis are not paid twice
    assert len(ams.results) == 1


def test_when_ams_is_down_the_finished_work_is_kept(client, openai, ams):
    ams.error_status = 500
    assert client.post(URL).status_code == 503
    openai.requests.clear()
    ams.error_status = None
    assert client.post(URL).status_code == 201
    assert openai.requests == []


def test_a_new_investigation_starts_from_the_beginning(client, openai, ams):
    client.post(URL)
    client.post(URL)
    assert openai.agents.count("Plan") == 2
    assert len(ams.results) == 2


def test_knowledge_is_searched_with_the_symptoms_and_then_with_the_cause(client, openai, knowledge):
    client.post(URL)
    symptoms, cause = knowledge.questions
    assert symptoms.startswith("Payments fail") and "PaymentProviderFailing" in symptoms
    assert cause == "Outage at the provider"

    diagnosis, plan = openai.requests[-2:]
    assert list(question(diagnosis)["knowledge"]) == ["1"]
    assert [passage["title"] for passage in question(plan)["knowledge"].values()] == [
        "Runbook: Payments",
        "Incident: Outage",
    ]
