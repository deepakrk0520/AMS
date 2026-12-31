"""Checks what the agents have answered. Pydantic has already checked the form; here it is about the content."""

import re
from typing import Any

from ams_ai.domain import Action, Diagnosis
from ams_ai.guardrails import change_texts
from ams_ai.guardrails.redaction import redact
from ams_common.text import without_hidden_characters

WITHOUT_EVIDENCE = 0.4
# A name with a dot, so http://api:8080 of our own network stays.
EXTERNAL_LINK = re.compile(r"https?://(?!localhost)[^\s/:]*\.[^\s)\]\"']+", re.IGNORECASE)


def limit_confidence(diagnosis: Diagnosis, number_of_findings: int) -> tuple[Diagnosis, list[str]]:
    """A cause without evidence is a guess, no matter how sure the model is."""
    supported = any(1 <= number <= number_of_findings for number in diagnosis.supporting_findings)
    if supported or diagnosis.confidence <= WITHOUT_EVIDENCE:
        return diagnosis, []
    causes = [
        cause.model_copy(update={"confidence": min(cause.confidence, WITHOUT_EVIDENCE)})
        for cause in diagnosis.possible_causes
    ]
    warning = "The AI was sure but named no evidence. Its confidence was lowered."
    return diagnosis.model_copy(update={"possible_causes": causes}), [warning]


def clean_result(analysis: dict[str, Any], actions: list[Action]) -> tuple[dict[str, Any], list[Action], list[str]]:
    """People will read this, also in the chat and in ServiceNow. So it must not lead them to a stranger's page."""
    removed_links = []

    def clean(text: str) -> str:
        text, count = EXTERNAL_LINK.subn("[link removed]", without_hidden_characters(text))
        removed_links.extend([text] * count)
        return redact(text)

    analysis = change_texts(analysis, clean)
    actions = [
        action.model_copy(update={"title": clean(action.title)[:200], "reason": clean(action.reason)})
        for action in actions
    ]
    warnings = ["A link to a page outside of our systems was removed from the answer."] if removed_links else []
    return analysis, actions, warnings
