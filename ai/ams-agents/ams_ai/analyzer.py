import json
from typing import Any

from ams_ai import prompts
from ams_ai.domain import Analysis, Incidents, LanguageModel

PROMPT = prompts.load("analyse_incident_v1")


class IncidentAnalyzer:
    """The use case of this service. It receives its two partners and does not know who they are."""

    def __init__(self, incidents: Incidents, model: LanguageModel) -> None:
        self.incidents = incidents
        self.model = model

    async def analyse(self, incident_id: str) -> dict[str, Any]:
        context = await self.incidents.context(incident_id)
        answer = await self.model.ask(PROMPT, describe(context), Analysis)
        author = f"{self.model.name}, {PROMPT.name}"
        return await self.incidents.add_analysis(incident_id, author, answer.content)


def describe(context: dict[str, Any]) -> str:
    """Chooses what the model gets to see. Names and email addresses of the AMS users are left out."""
    incident = context["incident"]
    facts = {
        "service": pick(context["service"], "name", "description", "status", "last_checked_at"),
        "incident": pick(incident, "title", "description", "severity", "status", "created_at"),
        "alerts": [
            pick(alert, "name", "summary", "severity", "status", "labels", "starts_at", "ends_at")
            for alert in incident["alerts"]
        ],
        "health_checks": context["health_checks"],
        "timeline": [pick(entry, "created_at", "action", "details") for entry in context["timeline"]],
        "earlier_incidents": [
            pick(earlier, "title", "severity", "created_at", "resolved_at")
            | {"analyses": [pick(analysis, "summary", "possible_causes") for analysis in earlier["analyses"]]}
            for earlier in context["earlier_incidents"]
        ],
    }
    return json.dumps(facts, ensure_ascii=False)


def pick(source: dict[str, Any], *fields: str) -> dict[str, Any]:
    return {field: source[field] for field in fields}
