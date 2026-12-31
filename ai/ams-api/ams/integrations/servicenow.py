import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.events import SERVICENOW, Event
from ams.incidents.models import ALLOWED_CHANGES, Incident, IncidentStatus, Severity, Ticket
from ams.incidents.service import change_status
from ams.integrations.http import call
from ams.integrations.models import Delivery, DeliveryStatus

TABLE = "/api/now/table/incident"

# Our words -> the numbers of ServiceNow. Impact and urgency together give its priority.
STATES = {
    IncidentStatus.OPEN: "1",
    IncidentStatus.INVESTIGATING: "2",
    IncidentStatus.RESOLVED: "6",
    IncidentStatus.CLOSED: "7",
}
URGENCIES = {Severity.CRITICAL: "1", Severity.WARNING: "2", Severity.INFO: "3"}

# ... and back. "On hold" (3) has no counterpart in AMS and changes nothing.
STATUSES = {
    "2": IncidentStatus.INVESTIGATING,
    "6": IncidentStatus.RESOLVED,
    "7": IncidentStatus.RESOLVED,
    "8": IncidentStatus.RESOLVED,  # cancelled
}


class ServiceNow:
    """Keeps one ticket in ServiceNow for each incident, in both directions (Anti-Corruption Layer).

    Only this file knows the words and numbers of ServiceNow.
    """

    name = "servicenow"

    def __init__(self, http: httpx.Client, close_code: str) -> None:
        self.http = http
        self.close_code = close_code

    # --- AMS -> ServiceNow

    def message(self, event: Event) -> dict | None:
        """Only the note is stored. All other fields are read when the message is sent, so they are up to date."""
        if event.actor == SERVICENOW:
            return None  # it comes from there
        details = event.details
        match event.action:
            case "incident.opened" | "incident.updated":
                note = ""
            case "incident.status_changed":
                note = details["comment"]
            case "incident.commented":
                note = details["text"]
            case "incident.analysed":
                note = f"Analysis of the AI: {details['summary']}"
            case "incident.action_decided":
                note = f"{details['title']}: {details['status']}. {details['comment']}"
            case "incident.remediation_finished":
                note = f"{details['command']} Result: {details['status']}. {details['detail']}"
            case "alert.firing":
                note = f"Alert {details['alert']}: {details['summary']}"
            case _:
                return None
        return {"note": note}

    def send(self, session: Session, delivery: Delivery) -> None:
        incident = delivery.incident
        fields = self.fields(incident) | {"work_notes": delivery.message["note"]}
        ticket = session.scalar(select(Ticket).where(Ticket.incident_id == incident.id).with_for_update())
        # A comment must not undo what a person has just done over there. So only a new status sends the state.
        if ticket is None or delivery.event == "incident.status_changed":
            fields |= self.state(incident)
        if ticket is None and (row := self.find(incident)) is None:
            row = self.request("POST", TABLE, json=fields)
        else:
            external_id = ticket.external_id if ticket else row["sys_id"]
            row = self.request("PATCH", f"{TABLE}/{external_id}", json=fields)
        if ticket is None:
            ticket = Ticket(incident_id=incident.id, external_id=row["sys_id"], number=row["number"], state="")
            session.add(ticket)
        ticket.state = fields.get("state", ticket.state)

    def fields(self, incident: Incident) -> dict[str, str]:
        urgency = URGENCIES[incident.severity]
        return {
            "short_description": incident.title,
            "description": f"Service: {incident.service.name}\n\n{incident.description}",
            "impact": urgency,
            "urgency": urgency,
            "correlation_id": str(incident.id),
            "correlation_display": "AI AMS",
        }

    def state(self, incident: Incident) -> dict[str, str]:
        state = {"state": STATES[incident.status]}
        if incident.status in (IncidentStatus.RESOLVED, IncidentStatus.CLOSED):
            state |= {"close_code": self.close_code, "close_notes": "Resolved in AI AMS"}
        return state

    # --- ServiceNow -> AMS

    def read_changes(self, session: Session) -> None:
        """What did people change over there? The tickets are locked, so nothing is sent for them meanwhile."""
        query = (
            select(Ticket)
            .join(Ticket.incident)
            .where(Incident.status != IncidentStatus.CLOSED)
            .order_by(Ticket.id.desc())
            .limit(100)
            .with_for_update(of=Ticket, skip_locked=True)
        )
        tickets = {ticket.external_id: ticket for ticket in session.scalars(query)}
        if not tickets:
            return
        for row in self.search(f"sys_idIN{','.join(tickets)}"):
            ticket = tickets[row["sys_id"]]
            if row["state"] != ticket.state and not self.has_unsent_changes(session, ticket):
                ticket.state = row["state"]
                self.apply(session, ticket.incident, row)

    def apply(self, session: Session, incident: Incident, row: dict[str, str]) -> None:
        status = STATUSES.get(row["state"])
        if status in ALLOWED_CHANGES[incident.status]:
            change_status(session, SERVICENOW, incident.id, status, row["close_notes"])

    def has_unsent_changes(self, session: Session, ticket: Ticket) -> bool:
        """Then ours are newer, and they win."""
        query = select(Delivery.id).where(
            Delivery.channel == self.name,
            Delivery.incident_id == ticket.incident_id,
            Delivery.status == DeliveryStatus.PENDING,
        )
        return session.scalar(query.limit(1)) is not None

    # --- Table API

    def find(self, incident: Incident) -> dict[str, str] | None:
        """Our last request may have created the ticket although we never got the answer."""
        rows = self.search(f"correlation_id={incident.id}")
        return rows[0] if rows else None

    def search(self, query: str) -> list[dict[str, str]]:
        return self.request("GET", TABLE, params={"sysparm_query": query, "sysparm_limit": 100})

    def request(self, method: str, path: str, params: dict | None = None, **options):
        params = (params or {}) | {"sysparm_fields": "sys_id,number,state,close_notes"}
        return call(self.http, method, path, params=params, **options).json()["result"]
