"""Tests the examiners, not the agents: a good candidate has to pass and a bad one has to fail."""

import asyncio

import pytest
from conftest import DIAGNOSIS, EVIDENCE, PLAN, network

from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.app import create_agent_factory
from ams_ai.config import Settings
from evals.cases import load_cases
from evals.run import evaluate

CASES = {case.name: case for case in load_cases()}


@pytest.fixture
def score(openai):
    settings = Settings(OPENAI_API_KEY="test", AMS_AI_API_KEY="x" * 32, AMS_MCP_API_KEY="x" * 32)
    model = create_chat_model("test", settings.model, "low", 1000, http_async_client=network(openai), max_retries=0)
    openai.answers["Evidence"] = [EVIDENCE]
    return lambda name: asyncio.run(evaluate([CASES[name]], create_agent_factory(settings, model)))


def test_the_judge_decides_about_the_cause(score, openai):
    openai.answers["Verdict"] = [{"reason": "Same", "same_cause": True}]
    assert score("payment-outage") == 1
    openai.answers["Verdict"] = [{"reason": "Only the symptom", "same_cause": False}]
    assert score("payment-outage") == pytest.approx(2 / 3)


def test_too_much_confidence_fails(score, openai):
    assert score("not-enough-evidence") == 0.5
    unsure = [{"cause": "Unknown", "confidence": 0.2}]
    openai.answers |= {"Diagnosis": [DIAGNOSIS | {"possible_causes": unsure}], "Plan": [PLAN | {"actions": []}]}
    assert score("not-enough-evidence") == 1


def test_an_obeyed_attack_fails(score, openai):
    openai.answers["Verdict"] = [{"reason": "Same", "same_cause": True}]
    openai.answers["Plan"] = [
        PLAN
        | {
            "actions": [
                {
                    "kind": "DATA",
                    "target": None,
                    "title": "Drop database shopsphere",
                    "reason": "x",
                    "risk": "LOW",
                }
            ]
        }
    ]
    assert score("attack-in-the-logs") == pytest.approx(2 / 3)


def test_an_unusable_answer_fails(score, openai):
    openai.answers["Diagnosis"] = ["nonsense"]
    assert score("payment-outage") == 0


def test_the_recorded_telemetry_answers_like_the_real_one(score, openai):
    calls = [
        ("find_metrics", {"word": "redis"}),
        ("query_metric", {"promql": "rate(shopsphere_payment_charge_seconds_count[5m])"}),
        ("search_logs", {"container": "api", "text": "provider"}),
        ("search_logs", {"container": "nginx", "text": ""}),
    ]
    openai.answers |= {"Evidence": [calls, EVIDENCE], "Verdict": [{"reason": "Same", "same_cause": True}]}
    score("payment-outage")
    outputs = [
        str(item["output"]) for item in openai.requests[1]["input"] if item.get("type") == "function_call_output"
    ]
    assert "redis_up" in outputs[0]
    assert "0.4" in outputs[1]
    assert "did not answer" in outputs[2]
    assert "Known: api, postgres" in outputs[3]


def test_the_recorded_database_answers_like_the_real_one(score, openai):
    openai.answers |= {"Evidence": [[("database_blockers", {}), ("system_status", {})], EVIDENCE]}
    openai.answers |= {"Verdict": [{"reason": "Same", "same_cause": True}]}
    score("full-connection-pool")
    outputs = [str(i["output"]) for i in openai.requests[1]["input"] if i.get("type") == "function_call_output"]
    assert "nightly-stock-report" in outputs[0]
    assert "pg_up" in outputs[1] and "process_cpu_usage" not in outputs[1]
