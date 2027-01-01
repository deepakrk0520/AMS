"""Shows an investigation as a tree of spans: workflow, agents, questions to the model, and tools.

The names come from OpenTelemetry's conventions for generative AI, so every tool that knows them can read our traces:
https://github.com/open-telemetry/semantic-conventions-genai (still in development). Only `ams.` names are our own.
"""

import json
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Any

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from opentelemetry import trace
from opentelemetry.trace import Span, SpanKind, StatusCode

from ams_ai.domain import Usage
from ams_ai.guardrails.redaction import redact
from ams_ai.ledger import INCIDENT

TRACER = trace.get_tracer("ams-ai")


@contextmanager
def start_span(
    operation: str, name: str, attributes: dict[str, Any], kind: SpanKind = SpanKind.INTERNAL
) -> Iterator[Span]:
    """Everything inside of the `with` block becomes a child of this span."""
    common = {"gen_ai.operation.name": operation, "gen_ai.conversation.id": INCIDENT.get()}
    with TRACER.start_as_current_span(
        f"{operation} {name}",
        kind=kind,
        attributes=common | attributes,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield span
        except BaseException as error:
            # Only its type. The message could contain a part of the conversation.
            mark_as_failed(span, type(error).__name__)
            raise


def mark_as_failed(span: Span, error_type: str) -> None:
    span.set_attribute("error.type", error_type)
    span.set_status(StatusCode.ERROR)


def record_usage(span: Span, usage: Usage) -> None:
    span.set_attribute("gen_ai.usage.input_tokens", usage.input_tokens)
    span.set_attribute("gen_ai.usage.output_tokens", usage.output_tokens)
    span.set_attribute("ams.cost_usd", usage.cost_usd)


class TraceModel(AgentMiddleware):
    """One span for each request to a model. It sits directly in front of the model, behind the redaction, so the span
    contains exactly what the model has received."""

    def __init__(self, prompt_name: str, model: str, usage_of: Callable[[AIMessage], Usage], content: bool) -> None:
        super().__init__()
        self.prompt, _, self.version = prompt_name.rpartition("_")
        self.model = model
        self.usage_of = usage_of
        self.content = content

    async def awrap_model_call(
        self, request: ModelRequest, handler: Callable[[ModelRequest], Awaitable[ModelResponse]]
    ) -> ModelResponse:
        attributes = {
            "gen_ai.provider.name": "openai",  # the local model speaks the same protocol
            "gen_ai.request.model": self.model,
            "gen_ai.prompt.name": self.prompt,
            "gen_ai.prompt.version": self.version,
        }
        with start_span("chat", self.model, attributes, SpanKind.CLIENT) as span:
            if self.content:
                span.set_attribute("gen_ai.system_instructions", as_json([request.system_message]))
                span.set_attribute("gen_ai.input.messages", as_json(request.messages))
            response = await handler(request)
            answer = response.result[0]
            record_usage(span, self.usage_of(answer))
            if self.content:
                span.set_attribute("gen_ai.output.messages", as_json([answer]))
            return response


class TraceTools(AgentMiddleware):
    """One span for each tool call, with the result as the model gets to see it. Refused calls are visible as well."""

    def __init__(self, content: bool) -> None:
        super().__init__()
        self.content = content

    async def awrap_tool_call(
        self, request: ToolCallRequest, handler: Callable[[ToolCallRequest], Awaitable[ToolMessage]]
    ) -> ToolMessage:
        call = request.tool_call
        attributes = {"gen_ai.tool.name": call["name"], "gen_ai.tool.call.id": call["id"]}
        with start_span("execute_tool", call["name"], attributes) as span:
            result = await handler(request)
            if result.status == "error":
                mark_as_failed(span, "tool_error")
            if self.content:
                span.set_attribute("gen_ai.tool.call.arguments", redact(json.dumps(call["args"])))
                span.set_attribute("gen_ai.tool.call.result", redact(result.text))
            return result


ROLES = {"system": "system", "human": "user", "ai": "assistant"}


def as_json(messages: list[AnyMessage]) -> str:
    return json.dumps([as_message(message) for message in messages], ensure_ascii=False)


def as_message(message: AnyMessage) -> dict[str, Any]:
    """The form of the conventions: a message consists of parts."""
    if isinstance(message, ToolMessage):
        part = {"type": "tool_call_response", "id": message.tool_call_id, "response": message.text}
        return {"role": "tool", "parts": [part]}
    parts = [{"type": "text", "content": message.text}] if message.text else []
    for call in getattr(message, "tool_calls", []):
        parts.append({"type": "tool_call", "id": call["id"], "name": call["name"], "arguments": call["args"]})
    return {"role": ROLES[message.type], "parts": parts}
