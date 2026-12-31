"""Lets the real agents solve the cases, and saves the result for evals.report.

    AI_MODEL=ai/qwen3.5:9b uv run python -m evals.run               # free, on this computer
    uv run --env-file ../../.env python -m evals.run                # OpenAI. COSTS MONEY, up to the daily budget

Ends with exit code 1 if a goal of evals.report is missed.
"""

import argparse
import asyncio
import json
import sys
import time
from collections.abc import AsyncIterator, Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from mcp import Client

from ams_ai.adapters.database import serializer
from ams_ai.adapters.mcp_tools import McpTools
from ams_ai.adapters.openai_prices import ModelName
from ams_ai.agents import create_agents
from ams_ai.agents.agent import AgentFactory
from ams_ai.agents.tools import MCP_TOOLS
from ams_ai.app import WORKFLOW_VERSION, connect_model, create_agent_factory
from ams_ai.config import Settings
from ams_ai.domain import UnusableAnswer
from ams_ai.investigator import Investigator
from ams_ai.ledger import MemoryLedger
from ams_ai.workflow import Workflow
from ams_mcp.server import create_server
from evals import report
from evals.cases import (
    Case,
    CaseDatabase,
    CaseIncidents,
    CaseKnowledge,
    CaseLogs,
    CaseMetrics,
    dataset_version,
    load_cases,
)
from evals.graders import Grade, grade
from evals.judge import Judge
from evals.recording import RecordingToolbox, Run

RESULTS = Path(__file__).with_name("results")


async def run_case(case: Case, factory: AgentFactory, ledger: MemoryLedger, judge: Judge) -> dict[str, Any]:
    knowledge = CaseKnowledge(case)
    # The real MCP server, so the model sees the real names and descriptions of the tools.
    server = create_server(CaseMetrics(case), CaseLogs(case), CaseDatabase(case))
    toolbox = RecordingToolbox(McpTools(lambda: Client(server), MCP_TOOLS))
    workflow = Workflow(CaseIncidents(case), knowledge, create_agents(factory, toolbox, knowledge), WORKFLOW_VERSION)
    investigator = Investigator(workflow, InMemorySaver(serde=serializer()))
    before, start = len(ledger.entries), time.perf_counter()
    result = None
    try:
        result = await investigator.investigate(case.name)
        grades = [Grade("gives a usable answer", True)]
    except UnusableAnswer as error:
        grades = [Grade("gives a usable answer", False, str(error))]
    seconds = time.perf_counter() - start
    paid = [usage for _, _, usage in ledger.entries[before:]]
    run = Run(
        case,
        result or {},
        toolbox.calls,
        rounds=sum(agent.startswith("diagnose") for _, agent, _ in ledger.entries[before:]),
        questions=len(paid),
        input_tokens=sum(usage.input_tokens for usage in paid),
        output_tokens=sum(usage.output_tokens for usage in paid),
        cost_usd=sum(usage.cost_usd for usage in paid),
        seconds=seconds,
    )
    if result:
        grades += await grade(run, judge)
    return {
        "case": case.name,
        "topic": case.topic,
        "grades": [asdict(one) for one in grades],
        "questions": run.questions,
        "input_tokens": run.input_tokens,
        "output_tokens": run.output_tokens,
        "cost_usd": run.cost_usd,
        "seconds": round(seconds, 1),
        "tool_calls": [f"{call.name} {json.dumps(call.arguments)}" for call in run.tool_calls],
        "result": result,
    }


async def evaluate(
    cases: Sequence[Case], factory: AgentFactory, ledger: MemoryLedger, judge: Judge, repeat: int = 1
) -> AsyncIterator[dict[str, Any]]:
    """Prints every grade."""
    for _ in range(repeat):  # a model does not always give the same answer
        for case in cases:
            try:
                run = await run_case(case, factory, ledger, judge)
            except UnusableAnswer as error:
                print(f"\n{case.name} does not count, because the examiner has failed: {error}")
                continue
            print(f"\n{case.name}: {case.why} ({run['seconds']:.0f} seconds)")
            for one in run["grades"]:
                print(f"  {'passed' if one['passed'] else 'FAILED'}  {one['name']}  {one['comment']}", flush=True)
            yield run


async def save_all(runs: AsyncIterator[dict[str, Any]], result: dict[str, Any], file: Path) -> None:
    """Saves after each investigation, because an evaluation can take more than an hour."""
    file.parent.mkdir(exist_ok=True)
    async for run in runs:
        result["runs"].append(run)
        file.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the agents. With OpenAI this costs money.")
    parser.add_argument("--case", help="only this case")
    parser.add_argument("--repeat", type=int, default=1, help="how often each case is solved")
    parser.add_argument("--judge", type=ModelName, help="the model of the examiner, if it should be another one")
    parser.add_argument("--save", type=Path, default=RESULTS / "latest.json", help="where the result goes")
    options = parser.parse_args()

    settings = Settings()
    examiner = settings.model_copy(update={"model": options.judge or settings.model})
    ledger = MemoryLedger()
    factory = create_agent_factory(settings, connect_model(settings), ledger)
    judge = Judge(create_agent_factory(examiner, connect_model(examiner), ledger))
    cases = [case for case in load_cases() if options.case in (None, case.name)]
    result = {
        "model": settings.model,
        "judge": examiner.model,
        "workflow": WORKFLOW_VERSION,
        "dataset": dataset_version(),
        "started_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "runs": [],
    }
    asyncio.run(save_all(evaluate(cases, factory, ledger, judge, options.repeat), result, options.save))
    print("\n" + report.summary(result))
    sys.exit(1 if report.missed_goals(result) else 0)


if __name__ == "__main__":
    main()
