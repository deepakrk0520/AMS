"""Lets the real agents solve the cases and prints a report.

    uv run --env-file ../../.env python -m evals.run

This asks the real language model and COSTS MONEY. The daily budget of the settings is the limit.
Ends with exit code 1 if fewer than 80 % of the grades are passed.
"""

import argparse
import asyncio
import sys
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
from ams_ai.workflow import Workflow
from ams_mcp.server import create_server
from evals.cases import Case, CaseDatabase, CaseIncidents, CaseKnowledge, CaseLogs, CaseMetrics, load_cases
from evals.graders import Grade, Verdict, grade

GOAL = 0.8


async def run_case(case: Case, factory: AgentFactory) -> list[Grade]:
    knowledge = CaseKnowledge(case)
    # The real MCP server, so the model sees the real names and descriptions of the tools.
    server = create_server(CaseMetrics(case), CaseLogs(case), CaseDatabase(case))
    agents = create_agents(factory, McpTools(lambda: Client(server), MCP_TOOLS), knowledge)
    workflow = Workflow(CaseIncidents(case), knowledge, agents, WORKFLOW_VERSION)
    investigator = Investigator(workflow, InMemorySaver(serde=serializer()))
    try:
        result = await investigator.investigate(case.name)
    except UnusableAnswer as error:
        return [Grade("gives a usable answer", False, str(error))]
    return await grade(case, result, factory.create("judge_cause_v1", Verdict))


async def evaluate(cases: Sequence[Case], factory: AgentFactory, repeat: int = 1) -> float:
    """Prints every grade and returns the share of those that are passed."""
    all_grades = []
    for case in cases:
        for _ in range(repeat):  # a model does not always give the same answer
            grades = await run_case(case, factory)
            all_grades += grades
            print(f"\n{case.name}: {case.why}")
            for one in grades:
                print(f"  {'passed' if one.passed else 'FAILED'}  {one.name}  {one.comment}")
    score = sum(one.passed for one in all_grades) / len(all_grades)
    print(f"\n{score:.0%} of {len(all_grades)} grades passed (goal: {GOAL:.0%})")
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
    score = asyncio.run(evaluate(cases, create_agent_factory(settings, model), options.repeat))
    sys.exit(0 if score >= GOAL else 1)


if __name__ == "__main__":
    main()
