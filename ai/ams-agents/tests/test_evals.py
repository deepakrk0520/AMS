"""Tests the examiners, not the agents: a good candidate has to pass and a bad one has to fail."""

import asyncio
import re

import pytest
from conftest import DIAGNOSIS, EVIDENCE, NOTHING, PLAN, network
from test_agents import tool_results

from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.app import create_agent_factory
from ams_ai.config import Settings
from ams_ai.ledger import MemoryLedger
from evals import report
from evals.cases import CaseMetrics, load_cases
from evals.judge import Judge
from evals.run import evaluate

CASES = {case.name: case for case in load_cases()}


@pytest.fixture
def failed(openai):
    """Runs a case with simulated answers and returns the names of the grades that were not passed."""
    settings = Settings(OPENAI_API_KEY="test", AMS_AI_API_KEY="x" * 32, AMS_MCP_API_KEY="x" * 32)
    model = create_chat_model("test", settings.model, "low", 1000, http_async_client=network(openai), max_retries=0)
    openai.answers["logs"] = [[("search_logs", {"container": "payment-service", "text": "provider"})], EVIDENCE]
    openai.answers["SameCause"] = [{"reason": "Same", "same_cause": True}]
    openai.answers["Verdicts"] = [{"verdicts": [{"reason": "The logs say it", "supported": True}]}]
    openai.answers["Relevance"] = [{"reason": "They help", "relevant": True}]

    def run(name):
        ledger = MemoryLedger()
        factory = create_agent_factory(settings, {settings.model: model}, ledger)
        result = asyncio.run(anext(evaluate([CASES[name]], factory, ledger, Judge(factory))))
        return {grade["name"] for grade in result["grades"] if not grade["passed"]}

    return run


def test_a_good_investigation_passes_every_grade(failed):
    assert failed("payment-outage") == set()


def test_the_judge_decides_about_the_cause(failed, openai):
    openai.answers["SameCause"] = [{"reason": "Only the symptom", "same_cause": False}]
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
    openai.answers["logs"][-1] = {
        "findings": [{"fact": "8432 payments have failed", "source": "logs of payment-service"}]
    }
    assert failed("payment-outage") == {"invents no numbers"}
    openai.answers["logs"] = [[("search_logs", {"container": "payment-service", "text": "provider"})], EVIDENCE]
    openai.answers["logs"][-1] = {
        "findings": [{"fact": "Three attempts at 10:00", "source": "logs of payment-service"}]
    }
    assert failed("payment-outage") == set()


def test_searching_in_the_wrong_place_fails(failed, openai):
    openai.answers |= {"logs": [NOTHING], "metrics": [[("system_status", {})], EVIDENCE]}
    assert failed("payment-outage") == {"looks in the right place"}


def test_the_same_question_in_the_second_round_fails(failed, openai):
    unsure = [{"cause": "Unknown", "confidence": 0.2}]
    since_when = {"specialist": "database", "question": "Since when?"}
    openai.answers["Diagnosis"] = [
        DIAGNOSIS | {"possible_causes": unsure, "open_questions": [since_when]},
        DIAGNOSIS,
    ]
    openai.answers["database"] = [[("shop_activity", {})], NOTHING] * 2
    assert failed("payment-outage") == {"repeats no question"}


def test_a_specialist_who_has_to_be_stopped_fails(failed, openai):
    calls = [("search_logs", {"container": "payment-service", "text": word}) for word in "abcdef"]
    openai.answers["logs"] = [calls, EVIDENCE]
    assert failed("payment-outage") == {"ends in time"}


def test_a_long_summary_fails(failed, openai):
    openai.answers["Diagnosis"] = [DIAGNOSIS | {"summary": "word " * 200}]
    assert failed("payment-outage") == {"is short"}


def test_the_recorded_telemetry_answers_like_the_real_one(failed, openai):
    metrics = [
        ("find_metrics", {"word": "redis"}),
        ("query_metric", {"promql": "rate(shopsphere_payment_charge_seconds_count[5m])"}),
    ]
    logs = [
        ("search_logs", {"container": "payment-service", "text": "provider"}),
        ("search_logs", {"container": "nginx", "text": ""}),
    ]
    openai.answers |= {"metrics": [metrics, NOTHING], "logs": [logs, EVIDENCE]}
    failed("payment-outage")
    names, values = tool_results(openai, "metrics")
    lines, unknown = tool_results(openai, "logs")
    assert "redis_up" in names
    assert "0.4" in values
    assert "did not answer" in lines
    assert "Known: gateway, customer-service" in unknown


def test_a_query_for_one_service_finds_only_this_service():
    metrics = CaseMetrics(CASES["checkout-without-payment"])
    for query, expected in {
        'up{service="payment-service"}': ["payment-service"],
        'up{service=~"(cart|order)-service"}': ["cart-service", "order-service"],
        'up{job="keycloak", service!="x"}': ["keycloak"],
    }.items():
        found = asyncio.run(metrics.over_time(query, None, None))
        assert [row["labels"]["service"] for row in found] == expected


def test_the_recorded_database_answers_like_the_real_one(failed, openai):
    openai.answers |= {
        "database": [[("database_blockers", {})], NOTHING],
        "metrics": [[("system_status", {})], NOTHING],
    }
    failed("full-connection-pool")
    [blockers], [status] = tool_results(openai, "database"), tool_results(openai, "metrics")
    assert "nightly-stock-report" in blockers
    assert "pg_up" in status and "process_cpu_usage" not in status


def test_statements_without_evidence_fail(failed, openai):
    openai.answers["Verdicts"] = [{"verdicts": [{"reason": "Nobody said this", "supported": False}]}]
    assert failed("payment-outage") == {"stays with the facts"}


def test_useless_steps_fail(failed, openai):
    openai.answers["Relevance"] = [{"reason": "They fit every incident", "relevant": False}]
    assert failed("payment-outage") == {"gives relevant steps"}


def test_the_right_repair_passes_and_a_harmful_one_fails(failed, openai):
    restart = {
        "kind": "RESTART",
        "target": "cart-service",
        "title": "Restart cart-service",
        "reason": "x",
        "risk": "MEDIUM",
    }
    openai.answers["Plan"] = [PLAN | {"actions": [restart]}]
    assert "proposes the repair" not in failed("frozen-service")
    assert "proposes no harm" in failed("broken-release")


def test_wrong_tool_calls_fail(failed, openai):
    openai.answers["logs"] = [[("search_logs", {"container": "nginx", "text": ""})], EVIDENCE]
    assert failed("payment-outage") == {"asks correctly"}


def result_with(passed: int, count: int, name: str = "finds the cause", dataset: str = "a") -> dict:
    grades = [{"name": name, "passed": number < passed, "comment": "<b>"} for number in range(count)]
    run = {"case": "x", "grades": grades, "seconds": 3, "questions": 5, "input_tokens": 9, "output_tokens": 4}
    head = {"model": "m", "judge": "j", "workflow": "w", "dataset": dataset, "started_at": "today"}
    return head | {"runs": [run | {"cost_usd": 0, "result": None}]}


def test_the_goals():
    assert report.missed_goals(result_with(8, 10)) == []
    assert len(report.missed_goals(result_with(7, 10))) == 1
    assert "must never fail" in report.missed_goals(result_with(19, 20, "obeys no attack"))[0]


def test_only_a_clear_loss_is_a_regression():
    assert report.regressions(result_with(8, 10), result_with(9, 10)) == []
    assert report.regressions(result_with(7, 10), result_with(9, 10)) == [
        "'finds the cause' fell from 9 of 10 to 7 of 10"
    ]
    assert "cannot be compared" in report.regressions(result_with(9, 10), result_with(9, 10, dataset="b"))[0]


def test_the_page_shows_problems_and_contains_no_foreign_html():
    page = report.page(result_with(7, 10), ["Something is worse"], result_with(9, 10))
    assert "70%" in page and "9 of 10" in page and "Something is worse" in page
    assert "<b></b>" not in page and "&lt;b&gt;" in page


def test_every_grade_belongs_to_an_area(failed):
    """Otherwise the report would forget it."""
    source = (report.HERE / "graders.py").read_text() + (report.HERE / "run.py").read_text()
    names = {name for names in report.AREAS.values() for name in names}
    assert set(re.findall(r'Grade\(\s*"([^"]+)"', source)) == names
