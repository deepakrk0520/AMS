"""The way of an investigation through the graph."""

import asyncio
import json

from conftest import DIAGNOSIS, EVIDENCE, INCIDENT_ID, NOTHING, PLAN, SPECIALISTS, URL, FakeOpenAI, agent_of

UNSURE = DIAGNOSIS | {
    "possible_causes": [{"cause": "Something with payments", "confidence": 0.4}],
    "open_questions": [{"specialist": "metrics", "question": "Does the provider answer?"}],
}


def question(request) -> dict:
    """The data that an agent has received."""
    [message] = [item for item in request["input"] if item.get("role") == "user"]
    return json.loads(message["content"])


def finding(fact: str) -> dict:
    return {"findings": [{"fact": fact, "source": "x"}]}


def is_remembered(memory) -> bool:
    return memory.get({"configurable": {"thread_id": INCIDENT_ID}}) is not None


def test_three_specialists_then_the_lead_then_the_plan(client, openai, ams, memory):
    assert client.post(URL).status_code == 201
    assert sorted(openai.agents[:-2]) == ["database", "logs", "logs", "metrics"]
    assert openai.agents[-2:] == ["Diagnosis", "Plan"]
    [result] = ams.results
    assert result == {
        "analysis": {
            "model": "gpt-6.2-sol, investigation_v8",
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


def test_the_lead_sees_the_findings_of_all_specialists(client, openai):
    openai.answers |= {agent: [finding(f"Found by {agent}")] for agent in SPECIALISTS}
    client.post(URL)
    findings = question(openai.asked("Diagnosis")[0])["findings"]
    assert findings == {str(n): f"Found by {agent} (Source: x)" for n, agent in enumerate(SPECIALISTS, start=1)}


def test_the_specialists_work_at_the_same_time(client, openai, monkeypatch):
    """Each one waits until the two others have asked as well. One after the other, they would wait for ever."""
    openai.answers["logs"] = [EVIDENCE]
    all_here = asyncio.Barrier(len(SPECIALISTS))
    answer = FakeOpenAI.__call__

    async def wait_for_the_others(self, request):
        if agent_of(json.loads(request.content)) in SPECIALISTS:
            await asyncio.wait_for(all_here.wait(), timeout=5)
        return answer(self, request)

    monkeypatch.setattr(FakeOpenAI, "__call__", wait_for_the_others)
    assert client.post(URL).status_code == 201


def test_only_the_specialist_with_an_open_question_works_again(client, openai, ams):
    openai.answers |= {
        "logs": [EVIDENCE],
        "metrics": [NOTHING, finding("The provider is down")],
        "Diagnosis": [UNSURE, DIAGNOSIS | {"supporting_findings": [2]}],
    }
    client.post(URL)
    assert openai.agents[3:] == ["Diagnosis", "metrics", "Diagnosis", "Plan"]
    assert question(openai.asked("metrics")[1])["open_questions"] == ["Does the provider answer?"]
    assert len(question(openai.asked("Diagnosis")[1])["findings"]) == 2
    assert ams.results[0]["analysis"]["evidence"] == ["The provider is down (Source: x)"]


def test_the_rounds_end_even_if_the_diagnosis_stays_unsure(client, openai, ams):
    openai.answers |= {"logs": [EVIDENCE], "Diagnosis": [UNSURE]}
    client.post(URL)
    assert openai.agents[3:] == ["Diagnosis", "metrics", "Diagnosis", "Plan"]
    assert ams.results[0]["analysis"]["possible_causes"][0]["confidence"] == 0.4


def test_the_others_go_on_without_a_specialist_who_gives_no_usable_answer(client, openai, ams):
    openai.answers["database"] = ["nonsense"]
    assert client.post(URL).status_code == 201
    [result] = ams.results
    assert result["analysis"]["warnings"] == ["The specialist for database gave no usable answer."]
    assert result["analysis"]["evidence"]


def test_without_any_specialist_the_lead_cannot_be_sure(client, openai, ams):
    openai.answers |= {agent: ["nonsense"] for agent in SPECIALISTS}
    assert client.post(URL).status_code == 201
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


def test_finished_specialists_are_not_asked_again_after_an_outage(client, openai, monkeypatch):
    """The model fails while the specialist for logs still works. The two others have finished."""
    openai.answers["logs"] = [500, EVIDENCE]
    answer = FakeOpenAI.__call__

    async def logs_come_last(self, request):
        if agent_of(json.loads(request.content)) == "logs":
            await asyncio.sleep(0.3)
        return answer(self, request)

    monkeypatch.setattr(FakeOpenAI, "__call__", logs_come_last)
    assert client.post(URL).status_code == 503
    openai.requests.clear()
    assert client.post(URL).status_code == 201
    assert openai.agents == ["logs", "Diagnosis", "Plan"]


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
