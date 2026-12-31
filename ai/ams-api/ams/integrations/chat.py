import httpx
from sqlalchemy.orm import Session

from ams.events import Event
from ams.incidents.models import Incident, IncidentStatus, Severity
from ams.integrations.http import call
from ams.integrations.models import Delivery


class Chat:
    """Messages to a Slack channel. Only what somebody should react to, or people stop reading."""

    name = "chat"

    def __init__(self, http: httpx.Client, webhook_url: str, public_url: str) -> None:
        self.http = http
        self.webhook_url = webhook_url
        self.public_url = public_url

    def message(self, event: Event) -> dict | None:
        incident: Incident = event.entity
        if incident.severity == Severity.INFO:
            return None
        match event.action:
            case "incident.opened":
                text = f"{incident.severity}: new incident"
            case "incident.analysed":
                text = "The AI has finished its analysis"
            case "incident.action_proposed":
                text = f"Approval needed ({event.details['risk']} risk): {event.details['title']}"
            case "incident.remediation_finished":
                text = f"Repair {event.details['status'].lower().replace('_', ' ')}: {event.details['command']}"
            case "incident.reminded":
                text = "Nobody is working on this"
            case "incident.status_changed" if incident.status == IncidentStatus.RESOLVED:
                text = "Resolved"
            case _:
                return None
        link = f"<{self.public_url}/incidents/{incident.id}|{escape(incident.title)}>"
        return {"text": f"{escape(text)} - {link}"}

    def send(self, session: Session, delivery: Delivery) -> None:
        call(self.http, "POST", self.webhook_url, json=delivery.message)


def escape(text: str) -> str:
    """Slack gives these three characters a meaning, for example in <!channel>, which would alert everybody."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
