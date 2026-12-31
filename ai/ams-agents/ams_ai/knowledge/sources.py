"""Where knowledge comes from. Each source delivers all its documents; ingestion.py finds out what is new."""

import re
from pathlib import Path
from typing import Any, Protocol

from ams_ai.domain import Document, Incidents

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


class Source(Protocol):
    kind: str

    async def documents(self) -> list[Document]: ...


class Runbooks:
    """Instructions that people have written, as Markdown files. The first line is the title."""

    kind = "runbook"

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    async def documents(self) -> list[Document]:
        return [self.read(file) for file in sorted(self.folder.glob("*.md"))]

    def read(self, file: Path) -> Document:
        text = file.read_text(encoding="utf-8")
        title = text.partition("\n")[0].removeprefix("# ")
        return Document(id=f"runbook/{file.stem}", kind=self.kind, title=f"Runbook: {title}", text=text)


class FinishedIncidents:
    """Experience: finished incidents during which a person wrote or decided something.

    Incidents that only the AI has worked on are left out. Otherwise it would learn from its own mistakes.
    """

    kind = "incident"

    def __init__(self, incidents: Incidents) -> None:
        self.incidents = incidents

    async def documents(self) -> list[Document]:
        finished = await self.incidents.finished()
        return [describe(incident) for incident in finished if incident["notes"] or incident["decisions"]]


def describe(incident: dict[str, Any]) -> Document:
    title, day = incident["title"], incident["created_at"][:10]
    alerts = [f"- {alert['name']}: {alert['summary']}" for alert in incident["alerts"]]
    decisions = [
        f"- {action['status']}: {action['title']} ({action['reason']}) {action['comment']}".rstrip()
        for action in incident["decisions"]
    ]
    causes = [f"- {cause['cause']}" for analysis in incident["analyses"][:1] for cause in analysis["possible_causes"]]
    text = "\n".join(
        [
            f"# {title}",
            "## What happened",
            f"Service {incident['service']['name']}, {incident['severity']}, on {day}. {incident['description']}",
            *alerts,
            "## What people wrote",
            *[f"- {note}" for note in incident["notes"]],
            "## Actions that people approved or rejected",
            *decisions,
            "## Causes that the AI suspected (not confirmed)",
            *causes,
        ]
    )
    return Document(
        id=f"incident/{incident['id']}",
        kind=FinishedIncidents.kind,
        title=f"Incident of {day}: {title}"[:200],
        text=EMAIL.sub("[email]", text),
    )
