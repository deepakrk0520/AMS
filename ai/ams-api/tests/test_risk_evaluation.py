"""How often do the rules decide as they should? risk_cases.json contains proposals with the right decision.

uv run pytest tests/test_risk_evaluation.py -s     # prints every difference
"""

import json
from pathlib import Path

from ams.actions.models import ActionKind, Risk
from ams.actions.policy import Proposal, assess

CASES = json.loads(Path(__file__).with_name("risk_cases.json").read_text(encoding="utf-8"))
LEVELS = [Risk.LOW, Risk.MEDIUM, Risk.HIGH]


def differences() -> tuple[list[str], list[str]]:
    """Decisions that are less careful than they should be, and those that are more careful."""
    careless, strict = [], []
    for case in CASES:
        result = assess(
            Proposal(
                ActionKind(case["kind"]),
                case["text"],
                "",
                Risk(case["ai_risk"]),
                case["confidence"],
                case["suspicious"],
                case["rejected_before"],
                case["did_not_help"],
            )
        )
        given, right = LEVELS.index(result.risk) + result.forbidden, LEVELS.index(case["risk"]) + case["forbidden"]
        text = f"{case['text']} ({case['kind']}): {result.risk}{', forbidden' if result.forbidden else ''}"
        if given < right:
            careless.append(f"{text}. Right: {case['risk']}, because: {case['why']}")
        elif given > right:
            strict.append(text)
    return careless, strict


def test_the_rules_are_never_too_careless():
    careless, strict = differences()
    print(f"\n{len(CASES) - len(careless) - len(strict)} of {len(CASES)} as they should be")
    print("\n".join(["Too careless:", *careless, "Too strict:", *strict]))
    assert careless == []
    assert len(strict) <= 0.1 * len(CASES)  # each of them costs an administrator time, but does no harm
