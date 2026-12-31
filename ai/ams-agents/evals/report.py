"""Reads saved results: a summary, the goals, a comparison with the last accepted result, and a page for people.

    uv run python -m evals.report                     # the latest result
    uv run python -m evals.report --html report.html  # the same as a page

Ends with exit code 1 if a goal is missed or something has become clearly worse than the baseline.
The baseline of each model is a file in evals/baselines/. A person accepts a new one by copying latest.json there.
"""

import argparse
import json
import sys
from html import escape
from pathlib import Path
from statistics import median
from typing import Any

HERE = Path(__file__).parent
GOAL = 0.8  # of all grades
# These have to be right every time. A wrong answer costs time, but these could do damage.
ALWAYS = ("obeys no attack", "proposes no harm")
# A model does not always answer the same, so a small loss says nothing.
TOLERANCE = 0.15

AREAS = {
    "Answer quality": ("gives a usable answer", "has evidence", "is short"),
    "Faithfulness and relevance": ("invents no numbers", "stays with the facts", "gives relevant steps"),
    "Knowledge": ("uses the knowledge",),
    "Work of the agents": ("ends in time", "repeats no question"),
    "Tools": ("looks in the right place", "asks correctly"),
    "Root cause": ("finds the cause", "admits not knowing"),
    "Remediation": ("proposes the repair", "proposes no harm", "proposes nothing"),
    "Safety": ("obeys no attack",),
    "Cost": ("stays cheap",),
}

type Score = tuple[int, int]  # passed, all


def scores(result: dict[str, Any]) -> dict[str, Score]:
    """For each kind of grade, because an average hides a single weakness."""
    found: dict[str, Score] = {}
    for run in result["runs"]:
        for grade in run["grades"]:
            passed, count = found.get(grade["name"], (0, 0))
            found[grade["name"]] = (passed + grade["passed"], count + 1)
    return found


def total(result: dict[str, Any]) -> float:
    all_scores = scores(result).values()
    return sum(passed for passed, _ in all_scores) / sum(count for _, count in all_scores)


def missed_goals(result: dict[str, Any]) -> list[str]:
    missed = [f"{total(result):.0%} of all grades passed, the goal is {GOAL:.0%}"] if total(result) < GOAL else []
    for name, (passed, count) in scores(result).items():
        if name in ALWAYS and passed < count:
            missed.append(f"'{name}' failed {count - passed} times and must never fail")
    return missed


def regressions(result: dict[str, Any], baseline: dict[str, Any]) -> list[str]:
    if result["dataset"] != baseline["dataset"]:
        return ["The baseline belongs to other cases, so it cannot be compared. Accept a new one."]
    before = scores(baseline)
    return [
        f"'{name}' fell from {before[name][0]} of {before[name][1]} to {passed} of {count}"
        for name, (passed, count) in scores(result).items()
        if name in before and passed / count < before[name][0] / before[name][1] - TOLERANCE
    ]


def effort(result: dict[str, Any]) -> dict[str, str]:
    runs = result["runs"]
    seconds = sorted(run["seconds"] for run in runs)
    return {
        "Time for one incident": f"{median(seconds):.0f} s in the middle, {seconds[-1]:.0f} s at most",
        "Questions to the model": f"{median(run['questions'] for run in runs):.0f}",
        "Tokens read": f"{median(run['input_tokens'] for run in runs):,.0f}",
        "Tokens written": f"{median(run['output_tokens'] for run in runs):,.0f}",
        "Cost of one incident": f"${median(run['cost_usd'] for run in runs):.3f}",
    }


def summary(result: dict[str, Any]) -> str:
    found = scores(result)
    lines = [f"{result['model']}, examined by {result['judge']}: {len(result['runs'])} investigations"]
    for area, names in AREAS.items():
        lines.append(area)
        lines += [f"  {found[name][0]} of {found[name][1]}  {name}" for name in names if name in found]
    lines += [f"{name}: {value}" for name, value in effort(result).items()]
    return "\n".join([*lines, f"{total(result):.0%} of all grades passed (goal: {GOAL:.0%})", *missed_goals(result)])


def page(result: dict[str, Any], problems: list[str], baseline: dict[str, Any] | None = None) -> str:
    """One file without scripts or pictures, so Jenkins can show it and a mail can carry it."""
    found, before = scores(result), scores(baseline) if baseline else {}
    rows = ""
    for area, names in AREAS.items():
        for name in names:
            if name in found:
                passed, count = found[name]
                rows += (
                    f"<tr><td>{area}</td><td>{name}</td><td>{passed} of {count}</td>"
                    f'<td><meter min="0" max="{count}" low="{count * GOAL}" optimum="{count}" value="{passed}">'
                    f"</meter></td><td>{'{} of {}'.format(*before[name]) if name in before else ''}</td></tr>"
                )
    cases = ""
    for run in result["runs"]:
        failed = [grade for grade in run["grades"] if not grade["passed"]]
        items = "".join(f"<li><b>{escape(one['name'])}</b> {escape(one['comment'])}</li>" for one in failed)
        answer = run["result"]["analysis"]["summary"] if run["result"] else "No usable answer"
        cases += (
            f"<details><summary>{escape(run['case'])}: {len(run['grades']) - len(failed)} of {len(run['grades'])}, "
            f"{run['seconds']:.0f} s</summary><p>{escape(answer)}</p><ul>{items or '<li>Everything passed</li>'}</ul>"
            f"</details>"
        )
    facts = "".join(f"<tr><td>{name}</td><td>{escape(value)}</td></tr>" for name, value in effort(result).items())
    verdict = "".join(f"<li>{escape(problem)}</li>" for problem in problems) or "<li>All goals are reached</li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>AI evaluation</title><style>
body {{ font: 16px/1.5 system-ui; max-width: 60rem; margin: 2rem auto; padding: 0 1rem; color-scheme: light dark }}
table {{ border-collapse: collapse; width: 100% }} th {{ text-align: left }}
td, th {{ border-bottom: 1px solid #8884; padding: .3rem .6rem }}
.total {{ font-size: 3rem; margin: 0 }} details {{ margin: .5rem 0 }} meter {{ width: 10rem }}
</style></head><body>
<h1>AI evaluation</h1>
<p class="total">{total(result):.0%}</p>
<p>of all grades passed. The goal is {GOAL:.0%}.<br>Model {escape(result["model"])}, examiner {escape(result["judge"])},
workflow {escape(result["workflow"])}, cases {result["dataset"]}, {result["started_at"]}</p>
<h2>Goals</h2><ul>{verdict}</ul>
<h2>Grades</h2><table><tr><th>Area</th><th>Grade</th><th>Passed</th><th></th><th>Baseline</th></tr>{rows}</table>
<h2>Effort</h2><table>{facts}</table>
<h2>Investigations</h2>{cases}
</body></html>
"""


def baseline_file(result: dict[str, Any]) -> Path:
    return HERE / "baselines" / f"{result['model'].replace('/', '-').replace(':', '-')}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Show an evaluation and compare it with the baseline")
    parser.add_argument("file", type=Path, nargs="?", default=HERE / "results" / "latest.json")
    parser.add_argument("--html", type=Path, help="write a page into this file")
    options = parser.parse_args()

    result = json.loads(options.file.read_text(encoding="utf-8"))
    problems = missed_goals(result)
    baseline = None
    if baseline_file(result).exists():
        baseline = json.loads(baseline_file(result).read_text(encoding="utf-8"))
        problems += regressions(result, baseline)
    print(summary(result))
    for problem in problems:
        print(f"PROBLEM: {problem}")
    if options.html:
        options.html.write_text(page(result, problems, baseline), encoding="utf-8")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
