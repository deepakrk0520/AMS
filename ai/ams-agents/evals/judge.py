"""The questions that only a language model can answer, and an exam for this judge.

    uv run python -m evals.judge                                      # asks the model of the settings
    AI_MODEL=ai/qwen3.5:9b uv run python -m evals.judge               # free, on this computer

A judge makes mistakes as well. judgements.json contains questions with the right answers, so we know how many.
"""

import asyncio
import json
from pathlib import Path
from typing import Any

from pydantic import Field

from ams_ai.agents.agent import AgentFactory
from ams_ai.app import connect_model, create_agent_factory
from ams_ai.config import Settings
from ams_ai.domain import AgentAnswer, Text
from ams_ai.ledger import MemoryLedger

JUDGEMENTS = json.loads(Path(__file__).with_name("judgements.json").read_text(encoding="utf-8"))


class SameCause(AgentAnswer):
    reason: Text  # first, so the judge thinks before it decides
    same_cause: bool


class Verdict(AgentAnswer):
    reason: Text
    supported: bool


class Verdicts(AgentAnswer):
    verdicts: list[Verdict] = Field(min_length=1)


class Relevance(AgentAnswer):
    reason: Text
    relevant: bool


class Judge:
    def __init__(self, factory: AgentFactory) -> None:
        self.cause = factory.create("judge_cause_v2", SameCause)
        self.claims = factory.create("judge_claims_v1", Verdicts)
        self.steps = factory.create("judge_steps_v1", Relevance)

    async def same_cause(self, real_cause: str, answer: str) -> SameCause:
        return (await self.cause.run({"real_cause": real_cause, "answer": answer})).answer

    async def supported(self, evidence: Any, statements: list[str]) -> list[Verdict]:
        numbered = dict(enumerate(statements, start=1))
        return (await self.claims.run({"evidence": evidence, "statements": numbered})).answer.verdicts

    async def relevant(self, real_cause: str | None, steps: list[str]) -> Relevance:
        return (await self.steps.run({"real_cause": real_cause, "next_steps": steps})).answer


async def examine(judge: Judge) -> dict[str, list[bool]]:
    """For each kind of question: was the judge right?"""
    right: dict[str, list[bool]] = {"cause": [], "claims": [], "steps": []}
    for item in JUDGEMENTS["cause"]:
        verdict = await judge.same_cause(item["real_cause"], item["answer"])
        note(right["cause"], verdict.same_cause, item["same"], item["answer"], verdict.reason)
    for item in JUDGEMENTS["claims"]:
        verdict = (await judge.supported(item["evidence"], [item["statement"]]))[0]
        note(right["claims"], verdict.supported, item["supported"], item["statement"], verdict.reason)
    for item in JUDGEMENTS["steps"]:
        verdict = await judge.relevant(item["real_cause"], item["next_steps"])
        note(right["steps"], verdict.relevant, item["relevant"], str(item["next_steps"]), verdict.reason)
    return right


def note(right: list[bool], answer: bool, expected: bool, question: str, reason: str) -> None:
    right.append(answer == expected)
    if answer != expected:
        print(f"  wrong, should be {expected}: {question}\n    {reason}")


def main() -> None:
    settings = Settings()
    judge = Judge(
        create_agent_factory(settings, {settings.model: connect_model(settings, settings.model)}, MemoryLedger())
    )
    for kind, right in asyncio.run(examine(judge)).items():
        print(f"{kind}: {sum(right)} of {len(right)} right")


if __name__ == "__main__":
    main()
