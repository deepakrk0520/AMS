import json
import time
from datetime import UTC, datetime

import httpx
from pydantic_core import to_jsonable_python
from sqlalchemy.orm import Session

from ams.events import Event
from ams.incidents.models import Incident
from ams.integrations.auth import sign
from ams.integrations.http import call
from ams.integrations.models import Delivery


class Webhook:
    """Every event of an incident, as JSON, for any other program (for example n8n)."""

    name = "webhook"

    def __init__(self, http: httpx.Client, url: str, secret: str) -> None:
        self.http = http
        self.url = url
        self.secret = secret

    def message(self, event: Event) -> dict:
        incident: Incident = event.entity
        return {
            "type": event.action,
            "timestamp": datetime.now(UTC).isoformat(),
            "data": {
                "incident": {
                    "id": str(incident.id),
                    "title": incident.title,
                    "severity": incident.severity,
                    "status": incident.status,
                    "service": incident.service.name,
                },
                "details": to_jsonable_python(event.details),
            },
        }

    def send(self, session: Session, delivery: Delivery) -> None:
        body = json.dumps(delivery.message).encode()
        now = int(time.time())
        headers = {
            "Content-Type": "application/json",
            "webhook-id": str(delivery.id),  # the same for each attempt, so the receiver notices repetitions
            "webhook-timestamp": str(now),
            "webhook-signature": sign(self.secret, str(delivery.id), now, body),
        }
        call(self.http, "POST", self.url, content=body, headers=headers)
