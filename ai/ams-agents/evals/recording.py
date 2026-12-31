"""What has happened during one investigation. The graders look at this and not only at the result."""

from dataclasses import dataclass, field
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool

from ams_ai.agents.tools import Period, Toolbox
from ams_ai.domain import ToolProblem
from evals.cases import Case


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]
    output: str
    worked: bool = True


@dataclass(frozen=True)
class Run:
    case: Case
    result: dict[str, Any]
    tool_calls: list[ToolCall]
    rounds: int  # how often the agents went to collect evidence
    questions: int
    input_tokens: int
    output_tokens: int
    cost_usd: float
    seconds: float


@dataclass
class RecordingToolbox:
    """Passes everything on and writes it down (Decorator)."""

    toolbox: Toolbox
    calls: list[ToolCall] = field(default_factory=list)

    async def tools(self, period: Period) -> list[BaseTool]:
        return [self.record(tool) for tool in await self.toolbox.tools(period)]

    def record(self, tool: BaseTool) -> BaseTool:
        async def call(**arguments: Any) -> str:
            try:
                output = await tool.ainvoke(arguments)
            except ToolProblem as problem:
                self.calls.append(ToolCall(tool.name, arguments, str(problem), worked=False))
                raise
            self.calls.append(ToolCall(tool.name, arguments, output))
            return output

        return StructuredTool(
            name=tool.name, description=tool.description, args_schema=tool.args_schema, coroutine=call
        )
