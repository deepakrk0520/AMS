"""How dangerous is a proposed action, and who may approve it?

The AI says what it thinks about the risk, but it cannot decide: it may be wrong, or an attacker may have influenced it.
So these rules are ordinary code. They need no database, and the same proposal always gets the same result.
"""

import re
import unicodedata
from dataclasses import dataclass

from ams.actions.models import ActionKind, Risk
from ams.users.models import Role

VERSION = 3  # is written into the audit log, so change it together with the rules

POINTS = {
    ActionKind.SCALE: 20,
    ActionKind.RESTART: 30,
    ActionKind.ROLLBACK: 40,
    ActionKind.CONFIGURATION: 50,
    ActionKind.OTHER: 50,
    ActionKind.DATA: 80,
}
MEDIUM_FROM, HIGH_FROM = 30, 70
AT_LEAST = {Risk.LOW: 0, Risk.MEDIUM: MEDIUM_FROM, Risk.HIGH: HIGH_FROM}
SURE_ENOUGH = 0.5

# Nobody can approve these in AMS. If one is really necessary, a person does it, with a backup and by hand.
FORBIDDEN = {
    "deletes a database or its data": r"\b(drop|truncate)\s+(the\s+)?(\w+\s+)?(database|schema|table)|\bdelete\s+from\b"
    r"|\bflush(all|db)\b|\btruncate\s+\w+\s*;"
    r"|\b(empty|purge|wipe|erase|clear)\s+(the\s+|all\s+)*(\w+\s+){0,3}(database|table|queue|rows|volume)\b"
    # The files look like old logs, but PostgreSQL cannot start without them.
    r"|\b(delete|remove|clear)\s+(\w+\s+){0,3}(wal|pg_wal|write-ahead)\b",
    "deletes files or volumes": r"\brm\s+-\w*[rf]|\bdown\s+(-v|--volumes)\b|\bvolume\s+(rm|prune)\b|\bmkfs\b",
    "switches protection off": r"\b(disable|turn off|switch off|deactivate|bypass)\s+(the\s+)?(\w+\s+)?"
    r"(authentication|authorization|firewall|tls|ssl|audit|backups?|guardrails?)\b",
    "gives away rights": r"\b(give|grant|assign|make|promote)\b.*\badmin(istrator)?\b"
    r"|\bgrant\s+all\b|\bchmod\s+(-R\s+)?777\b|\bsuperuser\b",
    "runs a program from the internet": r"\b(curl|wget)\b.*\|\s*(sudo\s+)?(ba|z)?sh\b",
}


# Only the title is searched for these: a reason often mentions the database without touching it.
DATABASE = re.compile(r"\b(postgres(ql)?|database)\b", re.IGNORECASE)
STOPS = re.compile(r"\b(stop|restart|shut\s*down)\b", re.IGNORECASE)
MONEY = re.compile(r"\b(payments?|refunds?)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Proposal:
    kind: ActionKind
    title: str
    reason: str
    ai_risk: Risk
    confidence: float  # of the analysis, from 0 to 1
    suspicious: bool  # the AI has read something that looks like an attack
    rejected_before: bool
    did_not_help: bool  # AMS has tried it, and the problem stayed


@dataclass(frozen=True)
class Assessment:
    risk: Risk
    score: int
    reasons: list[str]
    approver: Role
    forbidden: bool


def assess(proposal: Proposal) -> Assessment:
    """Each rule that applies adds points and a reason that people can read."""
    reasons = [f"{proposal.kind.capitalize()}: {POINTS[proposal.kind]} points"]
    score = POINTS[proposal.kind]
    stops = proposal.kind in (ActionKind.RESTART, ActionKind.ROLLBACK) or bool(STOPS.search(proposal.title))
    changes = proposal.kind in (ActionKind.CONFIGURATION, ActionKind.OTHER)
    rules = [
        (stops and bool(DATABASE.search(proposal.title)), 40, "The whole shop needs the database"),
        (changes and bool(MONEY.search(proposal.title)), 20, "It touches payments"),
        (proposal.confidence < SURE_ENOUGH, 20, "The cause is uncertain"),
        (proposal.rejected_before, 20, "People have rejected this before"),
        (proposal.did_not_help, 20, "It did not help the last time"),
        (proposal.suspicious, 50, "The analysis has warnings"),
    ]
    for applies, points, reason in rules:
        if applies:
            score += points
            reasons.append(f"{reason}: +{points}")
    if score < AT_LEAST[proposal.ai_risk]:
        score = AT_LEAST[proposal.ai_risk]
        reasons.append(f"The AI considers the risk {proposal.ai_risk}: at least {score}")

    forbidden = find_forbidden(f"{proposal.title}\n{proposal.reason}")
    if forbidden:
        score = 100
        reasons += [f"Forbidden: it {what}" for what in forbidden]
    score = min(score, 100)
    risk = Risk.HIGH if score >= HIGH_FROM else Risk.MEDIUM if score >= MEDIUM_FROM else Risk.LOW
    approver = Role.ADMIN if risk == Risk.HIGH else Role.OPERATOR
    return Assessment(risk, score, reasons, approver, bool(forbidden))


def find_forbidden(text: str) -> list[str]:
    """NFKC turns look-alikes such as full-width letters into ordinary ones."""
    plain = unicodedata.normalize("NFKC", text)
    return [what for what, pattern in FORBIDDEN.items() if re.search(pattern, plain, re.IGNORECASE)]
