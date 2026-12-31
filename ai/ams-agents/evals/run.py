"""Lets the real agents solve the cases and prints a report.

    uv run --env-file ../../.env python -m evals.run

This asks the real language model and COSTS MONEY. The daily budget of the settings is the limit.
Ends with exit code 1 if fewer than 80 % of the grades are passed.
"""

import argparse
import asyncio
import sys
import time
from collections.abc import Sequence

from langgraph.checkpoint.memory import InMemorySaver
from mcp import Client

from ams_ai.adapters.database import serializer
from ams_ai.adapters.mcp_tools import McpTools
from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.agents import create_agents
from ams_ai.agents.agent import AgentFactory
from ams_ai.agents.tools import MCP_TOOLS
from ams_ai.app import WORKFLOW_VERSION, create_agent_factory
from ams_ai.config import Settings
from ams_ai.domain import UnusableAnswer
from ams_ai.investigator import Investigator
from ams_ai.ledger import MemoryLedger
from ams_ai.workflow import Workflow
from ams_mcp.server import create_server
from evals.cases import Case, CaseDatabase, CaseIncidents, CaseKnowledge, CaseLogs, CaseMetrics, load_cases
from evals.graders import Grade, Verdict, grade
from evals.recording import RecordingToolbox, Run

GOAL = 0.8


async def run_case(case: Case, factory: AgentFactory, ledger: MemoryLedger) -> list[Grade]:
    knowledge = CaseKnowledge(case)
    # The real MCP server, so the model sees the real names and descriptions of the tools.
    server = create_server(CaseMetrics(case), CaseLogs(case), CaseDatabase(case))
    toolbox = RecordingToolbox(McpTools(lambda: Client(server), MCP_TOOLS))
    workflow = Workflow(CaseIncidents(case), knowledge, create_agents(factory, toolbox, knowledge), WORKFLOW_VERSION)
    investigator = Investigator(workflow, InMemorySaver(serde=serializer()))
    before, start = len(ledger.entries), time.perf_counter()
    try:
        result = await investigator.investigate(case.name)
    except UnusableAnswer as error:
        return [Grade("gives a usable answer", False, str(error))]
    seconds = time.perf_counter() - start
    paid = [usage for _, _, usage in ledger.entries[before:]]
    run = Run(
        case,
        result,
        toolbox.calls,
        questions=len(paid),
        input_tokens=sum(usage.input_tokens for usage in paid),
        output_tokens=sum(usage.output_tokens for usage in paid),
        cost_usd=sum(usage.cost_usd for usage in paid),
        seconds=seconds,
    )
    return [Grade("gives a usable answer", True), *await grade(run, factory.create("judge_cause_v1", Verdict))]


async def evaluate(cases: Sequence[Case], factory: AgentFactory, ledger: MemoryLedger, repeat: int = 1) -> list[Grade]:
    """Prints every grade, and returns all of them."""
    all_grades = []
    for case in cases:
        for _ in range(repeat):  # a model does not always give the same answer
            grades = await run_case(case, factory, ledger)
            all_grades += grades
            print(f"\n{case.name}: {case.why}")
            for one in grades:
                print(f"  {'passed' if one.passed else 'FAILED'}  {one.name}  {one.comment}")
    return all_grades


def report(grades: Sequence[Grade], cost_usd: float) -> float:
    """The share of passed grades: for each kind, because an average hides a single weakness, and for all."""
    print("\nSummary")
    for name in dict.fromkeys(one.name for one in grades):
        same = [one.passed for one in grades if one.name == name]
        print(f"  {sum(same)} of {len(same)}  {name}")
    score = sum(one.passed for one in grades) / len(grades)
    print(f"\n{score:.0%} of {len(grades)} grades passed (goal: {GOAL:.0%}). Cost: ${cost_usd:.2f}")
    return score


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the agents. This costs money.")
    parser.add_argument("--case", help="only this case")
    parser.add_argument("--repeat", type=int, default=1, help="how often each case is solved")
    options = parser.parse_args()

    settings = Settings()
    model = create_chat_model(
        settings.openai_api_key.get_secret_value(),
        settings.model,
        settings.reasoning_effort,
        settings.max_output_tokens,
    )
    cases = [case for case in load_cases() if options.case in (None, case.name)]
    ledger = MemoryLedger()
    grades = asyncio.run(evaluate(cases, create_agent_factory(settings, model, ledger), ledger, options.repeat))
    score = report(grades, asyncio.run(ledger.spent_today()))
    sys.exit(0 if score >= GOAL else 1)


if __name__ == "__main__":
    main()
