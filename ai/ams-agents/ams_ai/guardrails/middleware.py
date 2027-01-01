"""Puts the guardrails around an agent. AgentFactory gives them to every agent, so none can be forgotten."""

from collections.abc import Awaitable, Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import AnyMessage, HumanMessage, ToolMessage

from ams_ai.guardrails.injection import withhold_orders
from ams_ai.guardrails.redaction import redact
from ams_common.text import without_hidden_characters


class CheckToolResults(AgentMiddleware):
    """Logs and other results of tools can contain texts of strangers."""

    async def awrap_tool_call(
        self, request: ToolCallRequest, handler: Callable[[ToolCallRequest], Awaitable[ToolMessage]]
    ) -> ToolMessage:
        message = await handler(request)
        text = withhold_orders(without_hidden_characters(str(message.content)))
        return message.model_copy(update={"content": text})


class Redact(AgentMiddleware):
    """After this step nothing is added to a request any more, whichever model receives it.

    What the model wrote itself was made from redacted data."""

    async def awrap_model_call(
        self, request: ModelRequest, handler: Callable[[ModelRequest], Awaitable[ModelResponse]]
    ) -> ModelResponse:
        return await handler(request.override(messages=[redact_message(message) for message in request.messages]))


def redact_message(message: AnyMessage) -> AnyMessage:
    if isinstance(message, HumanMessage | ToolMessage):
        return message.model_copy(update={"content": redact(message.content)})
    return message
