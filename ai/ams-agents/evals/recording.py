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
    search: int = 1  # the calls of one specialist in one round have the same number


@dataclass(frozen=True)
class Run:
    case: Case
    result: dict[str, Any]
    tool_calls: list[ToolCall]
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
    searches: int = 0

    async def tools(self, period: Period) -> list[BaseTool]:
        self.searches += 1
        search = self.searches
        return [self.record(tool, search) for tool in await self.toolbox.tools(period)]

    def record(self, tool: BaseTool, search: int) -> BaseTool:
        async def call(**arguments: Any) -> str:
            try:
                output = await tool.ainvoke(arguments)
            except ToolProblem as problem:
                self.calls.append(ToolCall(tool.name, arguments, str(problem), False, search))
                raise
            self.calls.append(ToolCall(tool.name, arguments, output, True, search))
            return output

        return StructuredTool(
            name=tool.name, description=tool.description, args_schema=tool.args_schema, coroutine=call
        )
