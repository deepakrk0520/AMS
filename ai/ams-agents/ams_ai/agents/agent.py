import json
from collections.abc import Sequence
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    PIIMiddleware,
    ToolCallLimitMiddleware,
    ToolErrorMiddleware,
)
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from ams_ai import prompts
from ams_ai.agents.middleware import Metered, UsageOf
from ams_ai.agents.tools import Period
from ams_ai.domain import TelemetryError, UnusableAnswer

MAX_TOOL_CALLS = 12
MAX_MODEL_CALLS = 10


class Agent[T: BaseModel]:
    """A LangChain agent that receives data and answers with an object of a fixed type."""

    def __init__(self, graph: CompiledStateGraph) -> None:
        self.graph = graph

    async def run(self, data: dict[str, Any], period: Period | None = None) -> T:
        message = {"role": "user", "content": json.dumps(data, ensure_ascii=False, default=str)}
        result = await self.graph.ainvoke({"messages": [message]}, context=period)
        if result["structured_response"] is None:
            raise UnusableAnswer("The agent used up its questions without an answer")
        return result["structured_response"]


class AgentFactory:
    """Gives every agent the same model and the same protection (Factory).

    `protection` is shared by all agents: there is one budget and one circuit breaker.
    """

    def __init__(
        self, model: BaseChatModel, model_name: str, usage_of: UsageOf, protection: Sequence[AgentMiddleware]
    ) -> None:
        self.model = model
        self.model_name = model_name
        self.usage_of = usage_of
        self.protection = protection

    def create[T: BaseModel](self, prompt_name: str, answer_type: type[T], tools: Sequence[BaseTool] = ()) -> Agent[T]:
        limits = [
            # Too many tool calls are refused, and the agent answers with what it has.
            ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS),
            ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS, exit_behavior="end"),
            ToolErrorMiddleware(explain_error),
        ]
        graph = create_agent(
            self.model,
            tools,
            system_prompt=prompts.load(prompt_name),
            response_format=ProviderStrategy(answer_type, strict=True),
            context_schema=Period,
            middleware=[
                PIIMiddleware("email", apply_to_tool_results=True),
                *(limits if tools else []),
                Metered(prompt_name, self.model_name, self.usage_of),
                *self.protection,
            ],
            name=prompt_name,
            checkpointer=False,  # the workflow remembers the results of the agents, not their conversations
        )
        return Agent(graph)


def explain_error(error: Exception, request: Any) -> str | None:
    """Only our own, harmless messages reach the model. Everything else ends the investigation."""
    return str(error) if isinstance(error, TelemetryError) else None
