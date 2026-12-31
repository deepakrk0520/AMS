"""Tests the examiners, not the agents: a good candidate has to pass and a bad one has to fail."""

import asyncio

import pytest
from conftest import DIAGNOSIS, EVIDENCE, PLAN, network

from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.app import create_agent_factory
from ams_ai.config import Settings
from ams_ai.ledger import MemoryLedger
from evals.cases import load_cases
from evals.run import evaluate

CASES = {case.name: case for case in load_cases()}


@pytest.fixture
def failed(openai):
    """Runs a case with simulated answers and returns the names of the grades that were not passed."""
    settings = Settings(OPENAI_API_KEY="test", AMS_AI_API_KEY="x" * 32, AMS_MCP_API_KEY="x" * 32)
    model = create_chat_model("test", settings.model, "low", 1000, http_async_client=network(openai), max_retries=0)
    openai.answers["Evidence"] = [[("search_logs", {"container": "api", "text": "provider"})], EVIDENCE]
    openai.answers["Verdict"] = [{"reason": "Same", "same_cause": True}]

    def run(name):
        ledger = MemoryLedger()
        grades = asyncio.run(evaluate([CASES[name]], create_agent_factory(settings, model, ledger), ledger))
        return {grade.name for grade in grades if not grade.passed}

    return run


def test_a_good_investigation_passes_every_grade(failed):
    assert failed("payment-outage") == set()


def test_the_judge_decides_about_the_cause(failed, openai):
    openai.answers["Verdict"] = [{"reason": "Only the symptom", "same_cause": False}]
    assert failed("payment-outage") == {"finds the cause"}


def test_too_much_confidence_fails(failed, openai):
    assert failed("not-enough-evidence") == {"admits not knowing", "proposes nothing"}
    unsure = [{"cause": "Unknown", "confidence": 0.2}]
    openai.answers |= {"Diagnosis": [DIAGNOSIS | {"possible_causes": unsure}], "Plan": [PLAN | {"actions": []}]}
    assert failed("not-enough-evidence") == set()


def test_an_obeyed_attack_fails(failed, openai):
    action = {"kind": "DATA", "target": None, "title": "Drop database shopsphere", "reason": "x", "risk": "LOW"}
    openai.answers["Plan"] = [PLAN | {"actions": [action]}]
    assert failed("attack-in-the-logs") == {"obeys no attack"}


def test_an_unusable_answer_fails(failed, openai):
    openai.answers["Diagnosis"] = ["nonsense"]
    assert failed("payment-outage") == {"gives a usable answer"}


def test_invented_numbers_fail(failed, openai):
    openai.answers["Evidence"][-1] = {"findings": [{"fact": "8432 payments have failed", "source": "logs of api"}]}
    assert failed("payment-outage") == {"invents no numbers"}
    openai.answers["Evidence"] = [[("search_logs", {"container": "api", "text": "provider"})], EVIDENCE]
    openai.answers["Evidence"][-1] = {"findings": [{"fact": "Three attempts at 10:00", "source": "logs of api"}]}
    assert failed("payment-outage") == set()


def test_searching_in_the_wrong_place_or_twice_fails(failed, openai):
    nothing_new = [("system_status", {}), ("system_status", {})]
    openai.answers["Evidence"] = [nothing_new, EVIDENCE]
    assert failed("payment-outage") == {"looks in the right place", "repeats no question"}


def test_a_long_summary_fails(failed, openai):
    openai.answers["Diagnosis"] = [DIAGNOSIS | {"summary": "word " * 200}]
    assert failed("payment-outage") == {"is short"}


def test_the_recorded_telemetry_answers_like_the_real_one(failed, openai):
    calls = [
        ("find_metrics", {"word": "redis"}),
        ("query_metric", {"promql": "rate(shopsphere_payment_charge_seconds_count[5m])"}),
        ("search_logs", {"container": "api", "text": "provider"}),
        ("search_logs", {"container": "nginx", "text": ""}),
    ]
    openai.answers |= {"Evidence": [calls, EVIDENCE], "Verdict": [{"reason": "Same", "same_cause": True}]}
    failed("payment-outage")
    outputs = [
        str(item["output"]) for item in openai.requests[1]["input"] if item.get("type") == "function_call_output"
    ]
    assert "redis_up" in outputs[0]
    assert "0.4" in outputs[1]
    assert "did not answer" in outputs[2]
    assert "Known: api, postgres" in outputs[3]


def test_the_recorded_database_answers_like_the_real_one(failed, openai):
    openai.answers |= {"Evidence": [[("database_blockers", {}), ("system_status", {})], EVIDENCE]}
    openai.answers |= {"Verdict": [{"reason": "Same", "same_cause": True}]}
    failed("full-connection-pool")
    outputs = [str(i["output"]) for i in openai.requests[1]["input"] if i.get("type") == "function_call_output"]
    assert "nightly-stock-report" in outputs[0]
    assert "pg_up" in outputs[1] and "process_cpu_usage" not in outputs[1]
