import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ToolCallLimitMiddleware,
    ToolErrorMiddleware,
)
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from ams_ai import prompts
from ams_ai.agents.middleware import AnswerInTime, Metered, RefuseRepeats, UsageOf
from ams_ai.domain import Ledger, ToolProblem, UnusableAnswer
from ams_ai.guardrails import change_texts
from ams_ai.guardrails.injection import WITHHELD, withhold_orders
from ams_ai.guardrails.middleware import CheckToolResults, Redact
from ams_common.text import without_hidden_characters

MAX_TOOL_CALLS = 12
MAX_MODEL_CALLS = 10
MAX_TEXT = 3000


@dataclass(frozen=True)
class Reply[T: BaseModel]:
    answer: T
    warnings: list[str]


class Agent[T: BaseModel]:
    """A LangChain agent that receives data and answers with an object of a fixed type."""

    def __init__(self, graph: CompiledStateGraph) -> None:
        self.graph = graph

    async def run(self, data: dict[str, Any]) -> Reply[T]:
        clean = change_texts(data, lambda text: without_hidden_characters(text)[:MAX_TEXT])
        safe = change_texts(clean, withhold_orders)
        warnings = ["The data of the incident contains orders to an AI."] if safe != clean else []
        message = {"role": "user", "content": json.dumps(safe, ensure_ascii=False, default=str)}
        result = await self.graph.ainvoke({"messages": [message]})
        if result["structured_response"] is None:
            raise UnusableAnswer("The agent used up its questions without an answer")
        for answer in result["messages"]:
            if isinstance(answer, ToolMessage) and WITHHELD in answer.content:
                warnings.append(f"A result of the tool {answer.name} contains orders to an AI.")
        return Reply(result["structured_response"], warnings)


class AgentFactory:
    """Gives every agent the same model and the same protection (Factory).

    `protection` is shared by all agents: there is one budget and one circuit breaker.
    """

    def __init__(
        self,
        model: BaseChatModel,
        model_name: str,
        usage_of: UsageOf,
        ledger: Ledger,
        protection: Sequence[AgentMiddleware],
    ) -> None:
        self.model = model
        self.model_name = model_name
        self.usage_of = usage_of
        self.ledger = ledger
        self.protection = protection

    def create[T: BaseModel](self, prompt_name: str, answer_type: type[T], tools: Sequence[BaseTool] = ()) -> Agent[T]:
        limits = [
            # Too many tool calls are refused, and the agent answers with what it has.
            ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS),
            AnswerInTime(MAX_MODEL_CALLS),
            ModelCallLimitMiddleware(run_limit=MAX_MODEL_CALLS, exit_behavior="end"),
            RefuseRepeats(),
            ToolErrorMiddleware(explain_error),
        ]
        graph = create_agent(
            self.model,
            tools,
            system_prompt=prompts.load(prompt_name),
            response_format=ProviderStrategy(answer_type, strict=True),
            middleware=[
                *([CheckToolResults(), *limits] if tools else []),
                Metered(prompt_name, self.model_name, self.usage_of, self.ledger),
                *self.protection,
                Redact(),
            ],
            name=prompt_name,
            checkpointer=False,  # the workflow remembers the results of the agents, not their conversations
        )
        return Agent(graph)


def explain_error(error: Exception, request: Any) -> str | None:
    """Only our own, harmless messages reach the model. Everything else ends the investigation."""
    return str(error) if isinstance(error, ToolProblem) else None
