"""The spans of an investigation. They stay in memory instead of going to Tempo."""

import json
import logging

import pytest
from conftest import INCIDENT_ID, URL
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from ams_common.logs import JsonFormatter

EXPORTER = InMemorySpanExporter()


@pytest.fixture(scope="module", autouse=True)
def provider():
    """OpenTelemetry allows only one for each process."""
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(EXPORTER))
    trace.set_tracer_provider(provider)


@pytest.fixture
def spans(start_app):
    """Investigates and returns the spans."""

    def investigate(**settings):
        EXPORTER.clear()
        with start_app(wait_seconds=10**9, **settings) as client:
            client.post(URL)
        return EXPORTER.get_finished_spans()

    return investigate


def named(spans, name):
    return [span for span in spans if span.name == name]


def test_one_investigation_is_one_trace(spans):
    found = spans()
    [root] = named(found, "invoke_workflow investigation")
    assert root.attributes["gen_ai.conversation.id"] == INCIDENT_ID
    of_this_trace = [span for span in found if span.context.trace_id == root.context.trace_id]

    agents = [span for span in of_this_trace if span.name.startswith("invoke_agent")]
    assert sorted(span.attributes["gen_ai.agent.name"] for span in agents) == [
        "collect_database_v1",
        "collect_logs_v1",
        "collect_metrics_v1",
        "diagnose_incident_v5",
        "plan_resolution_v4",
    ]
    assert {span.parent.span_id for span in agents} == {root.context.span_id}

    [logs] = named(of_this_trace, "invoke_agent collect_logs_v1")
    children = [span.name for span in of_this_trace if span.parent and span.parent.span_id == logs.context.span_id]
    assert sorted(children) == ["chat gpt-6.2-sol", "chat gpt-6.2-sol", "execute_tool search_logs"]


def test_the_trace_goes_on_in_the_mcp_server(spans):
    """The MCP library passes the trace on. So one trace shows both services."""
    found = spans()
    [ours] = named(found, "execute_tool search_logs")
    [server] = named(found, "tools/call search_logs")
    assert server.context.trace_id == ours.context.trace_id


def test_a_question_has_its_tokens_and_its_cost(spans):
    question = named(spans(), "chat gpt-6.2-sol")[0].attributes
    assert question["gen_ai.usage.input_tokens"] == 1000
    assert question["gen_ai.usage.output_tokens"] == 500
    assert question["ams.cost_usd"] == pytest.approx(0.007)
    assert question["gen_ai.prompt.version"] == "v1"


def test_normally_the_trace_contains_no_prompts_and_no_results(spans):
    everything = str([dict(span.attributes) for span in spans()])
    assert "PaymentProviderFailing" not in everything
    assert "Provider did not answer" not in everything


def test_prompts_and_results_are_in_the_trace_if_wanted(spans):
    found = spans(trace_content=True)
    lead = next(
        s for s in named(found, "chat gpt-6.2-sol") if s.attributes["gen_ai.prompt.name"] == "diagnose_incident"
    )
    [message] = json.loads(lead.attributes["gen_ai.input.messages"])
    assert message["role"] == "user"
    assert "PaymentProviderFailing" in message["parts"][0]["content"]
    assert "You lead a team" in lead.attributes["gen_ai.system_instructions"]
    assert "Outage at the provider" in lead.attributes["gen_ai.output.messages"]
    [tool] = named(found, "execute_tool search_logs")
    assert json.loads(tool.attributes["gen_ai.tool.call.arguments"]) == {"container": "api", "text": "provider"}
    assert "Provider did not answer" in tool.attributes["gen_ai.tool.call.result"]


def test_the_trace_contains_no_personal_data(spans):
    """The log line in conftest.py contains an address."""
    everything = str([dict(span.attributes) for span in spans(trace_content=True)])
    assert "[email]" in everything
    assert "ada@example.com" not in everything


def test_an_error_is_visible_without_its_message(spans, openai):
    openai.answers["Diagnosis"] = [500]
    found = spans()
    for name in ("invoke_agent diagnose_incident_v5", "invoke_workflow investigation"):
        [span] = named(found, name)
        assert span.attributes["error.type"] == "ModelUnavailable"
        assert not span.status.is_ok
    assert "secret details" not in "".join(span.to_json() for span in found)


def test_health_checks_leave_no_trace(client):
    EXPORTER.clear()
    client.get("/api/v1/health")
    client.get("/metrics")
    assert EXPORTER.get_finished_spans() == ()


def test_a_log_line_names_its_trace():
    record = logging.makeLogRecord({"msg": "hello"})
    assert "traceId" not in json.loads(JsonFormatter().format(record))
    with trace.get_tracer("test").start_as_current_span("x") as span:
        trace_id = json.loads(JsonFormatter().format(record))["traceId"]
    assert int(trace_id, 16) == span.get_span_context().trace_id
