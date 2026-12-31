"""ServiceNow, the chat and the webhook, each simulated at the network level."""

import base64
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import update

from ams.config import Settings
from ams.database import SessionLocal
from ams.integrations import delivery
from ams.integrations.http import PermanentError
from ams.integrations.models import Delivery
from ams.tasks import read_tickets, send_messages

SECRET = "whsec_" + base64.b64encode(b"a secret with at least 24 bytes").decode()


class OtherSystems:
    """All three systems behind one simulated network. `errors` maps a host to the answers it gives instead."""

    def __init__(self) -> None:
        self.tickets = {}
        self.chat = []
        self.webhooks = []
        self.errors = {}
        self.tokens = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host.partition(".")[0]
        if self.errors.get(host):
            error = self.errors[host].pop(0)
            if isinstance(error, Exception):
                raise error
            if error:
                return error
        return getattr(self, f"answer_{host}")(request)

    def answer_chat(self, request):
        self.chat.append(json.loads(request.content)["text"])
        return httpx.Response(200, text="ok")

    def answer_receiver(self, request):
        self.webhooks.append(request)
        return httpx.Response(204)

    def answer_servicenow(self, request):
        if request.url.path == "/oauth_token.do":
            assert parse_qs(request.content.decode())["client_secret"] == ["secret"]
            self.tokens += 1
            return httpx.Response(200, json={"access_token": f"token{self.tokens}", "expires_in": 1800})
        if request.headers["Authorization"] != f"Bearer token{self.tokens}":
            return httpx.Response(401)
        if request.method == "GET":
            field, values = request.url.params["sysparm_query"].replace("sys_idIN", "sys_id=").split("=")
            found = [ticket for ticket in self.tickets.values() if ticket[field] in values.split(",")]
            return httpx.Response(200, json={"result": found})
        fields = json.loads(request.content)
        if request.method == "POST":
            id = f"id{len(self.tickets) + 1}"
            self.tickets[id] = {
                "sys_id": id,
                "number": f"INC000{len(self.tickets) + 1}",
                "notes": [],
                "close_notes": "",
            }
        else:
            id = request.url.path.rpartition("/")[2]
        self.tickets[id] |= fields
        self.tickets[id]["notes"].append(fields["work_notes"])
        return httpx.Response(200, json={"result": self.tickets[id]})


@pytest.fixture
def others(monkeypatch):
    others = OtherSystems()
    settings = Settings(
        servicenow_url="http://servicenow.test",
        servicenow_client_id="ams",
        servicenow_client_secret="secret",
        chat_webhook_url="http://chat.test/services/very-secret",
        webhook_url="http://receiver.test/hook",
        webhook_secret=SECRET,
    )
    monkeypatch.setattr(delivery, "channels", delivery.create_channels(settings, httpx.MockTransport(others)))
    return others


def ticket(others):
    [ticket] = others.tickets.values()
    return ticket


def change_status(client, id, status, comment=""):
    assert client.post(f"incidents/{id}/status", json={"status": status, "comment": comment}).status_code == 200


def deliveries(admin, **filters):
    return admin.get("integrations/deliveries", params=filters).json()["items"]


def make_due():
    with SessionLocal.begin() as session:
        session.execute(update(Delivery).values(next_attempt_at=datetime.now(UTC)))


# --- ServiceNow


def test_an_incident_becomes_a_ticket(others, admin, incident_id):
    send_messages()
    found = ticket(others)
    assert (found["short_description"], found["urgency"], found["state"]) == ("Checkout is slow", "2", "1")
    assert found["correlation_id"] == incident_id
    assert admin.get(f"incidents/{incident_id}").json()["ticket"] == {"external_id": "id1", "number": "INC0001"}


def test_changes_update_the_same_ticket(others, admin, incident_id):
    send_messages()
    admin.patch(f"incidents/{incident_id}", json={"severity": "CRITICAL"})
    admin.post(f"incidents/{incident_id}/comments", json={"text": "I am on it"})
    change_status(admin, incident_id, "RESOLVED", "Certificate renewed")
    send_messages()
    found = ticket(others)
    assert (found["urgency"], found["state"], found["close_code"]) == ("1", "6", "Solution provided")
    assert found["notes"] == ["", "", "I am on it", "Certificate renewed"]


def test_a_lost_answer_does_not_create_a_second_ticket(others, admin, incident_id):
    """ServiceNow has created the ticket, but the connection broke before the answer arrived."""
    create = others.answer_servicenow

    def create_and_break(request):
        answer = create(request)
        if request.method == "POST" and "table" in request.url.path:
            others.answer_servicenow = create
            raise httpx.ReadTimeout("lost")
        return answer

    others.answer_servicenow = create_and_break
    send_messages()
    assert admin.get(f"incidents/{incident_id}").json()["ticket"] is None
    make_due()
    send_messages()
    assert ticket(others)["number"] == "INC0001"
    assert admin.get(f"incidents/{incident_id}").json()["ticket"]["number"] == "INC0001"


def test_a_change_in_servicenow_changes_the_incident(others, admin, incident_id):
    send_messages()
    ticket(others).update(state="6", close_notes="Fixed by the network team")
    read_tickets()
    assert admin.get(f"incidents/{incident_id}").json()["status"] == "RESOLVED"
    entry = admin.get(f"incidents/{incident_id}/timeline").json()[-1]
    assert (entry["actor"], entry["details"]["comment"]) == ("servicenow", "Fixed by the network team")

    before = len(ticket(others)["notes"])
    send_messages()
    read_tickets()
    assert len(ticket(others)["notes"]) == before  # no echo


def test_a_state_without_counterpart_changes_nothing(others, admin, incident_id):
    send_messages()
    ticket(others)["state"] = "3"
    read_tickets()
    assert admin.get(f"incidents/{incident_id}").json()["status"] == "OPEN"


@pytest.mark.parametrize(("state", "status"), [("6", "RESOLVED"), ("3", "OPEN")])
def test_a_comment_does_not_undo_a_change_in_servicenow(others, admin, incident_id, state, status):
    """Somebody has changed the ticket, and AMS sends a comment before it has read the change."""
    send_messages()
    ticket(others)["state"] = state
    admin.post(f"incidents/{incident_id}/comments", json={"text": "Hello"})
    send_messages()
    read_tickets()
    admin.post(f"incidents/{incident_id}/comments", json={"text": "Hello again"})
    send_messages()
    assert ticket(others)["state"] == state
    assert admin.get(f"incidents/{incident_id}").json()["status"] == status


def test_our_unsent_change_wins(others, admin, incident_id):
    send_messages()
    ticket(others)["state"] = "6"
    change_status(admin, incident_id, "INVESTIGATING")
    read_tickets()
    assert admin.get(f"incidents/{incident_id}").json()["status"] == "INVESTIGATING"
    send_messages()
    assert ticket(others)["state"] == "2"


def test_the_token_is_used_again_and_renewed_when_refused(others, admin, incident_id):
    send_messages()
    admin.post(f"incidents/{incident_id}/comments", json={"text": "One"})
    send_messages()
    assert others.tokens == 1
    others.errors["servicenow"] = [httpx.Response(401)]
    admin.post(f"incidents/{incident_id}/comments", json={"text": "Two"})
    send_messages()
    assert others.tokens == 2
    assert ticket(others)["notes"][-1] == "Two"


# --- Chat and webhook


def test_the_chat_hears_only_what_matters(others, admin, service_id):
    data = {"title": "Pay <!channel> & go", "severity": "CRITICAL", "service_id": service_id}
    id = admin.post("incidents", json=data).json()["id"]
    admin.post("incidents", json=data | {"severity": "INFO"})
    admin.post(f"incidents/{id}/comments", json={"text": "Hello"})
    change_status(admin, id, "RESOLVED")
    send_messages()
    link = f"<http://localhost:8089/incidents/{id}|Pay &lt;!channel&gt; &amp; go>"
    assert others.chat == [f"CRITICAL: new incident - {link}", f"Resolved - {link}"]


def test_the_receiver_can_check_the_signature(others, incident_id):
    """Checked by hand, as a receiver would do it."""
    send_messages()
    [request] = others.webhooks
    id, sent_at = request.headers["webhook-id"], request.headers["webhook-timestamp"]
    signed = f"{id}.{sent_at}.{request.content.decode()}".encode()
    key = base64.b64decode(SECRET.removeprefix("whsec_"))
    expected = base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest()).decode()
    assert request.headers["webhook-signature"] == f"v1,{expected}"
    assert abs(time.time() - int(sent_at)) < 5

    message = json.loads(request.content)
    assert message["type"] == "incident.opened"
    assert message["data"]["incident"]["service"] == "shopsphere-api"


def test_the_signature_equals_the_example_of_the_standard():
    from ams.integrations.auth import sign

    secret = "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw"
    body = b'{"test": 2432232314}'
    signature = sign(secret, "msg_p5jXN8AQM9LWM0D4loKWxJek", 1614265330, body)
    assert signature == "v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE="


# --- Failures


def test_an_outage_postpones_and_keeps_the_order(others, admin, incident_id):
    others.errors["receiver"] = [httpx.ConnectError("down")]
    admin.post(f"incidents/{incident_id}/comments", json={"text": "Hello"})
    send_messages()
    send_messages()
    assert others.webhooks == []  # the comment waits for the first message
    [second, first] = [entry for entry in deliveries(admin) if entry["channel"] == "webhook"]
    assert (first["attempts"], first["error"], second["attempts"]) == (1, "ConnectError", 0)

    make_due()
    send_messages()
    assert [json.loads(request.content)["type"] for request in others.webhooks] == [
        "incident.opened",
        "incident.commented",
    ]


def test_one_system_does_not_hold_up_the_others(others, incident_id):
    others.errors["servicenow"] = [httpx.Response(503)]
    send_messages()
    assert (len(others.chat), len(others.webhooks), others.tickets) == (1, 1, {})


def test_the_other_system_says_how_long_to_wait(others, admin, incident_id):
    others.errors["chat"] = [httpx.Response(429, headers={"Retry-After": "120"})]
    send_messages()
    [waiting] = deliveries(admin, status="PENDING")
    assert datetime.fromisoformat(waiting["next_attempt_at"]) > datetime.now(UTC) + timedelta(seconds=110)


def test_a_refused_message_is_reported_and_can_be_sent_again(others, admin, incident_id):
    others.errors["chat"] = [httpx.Response(404)]
    send_messages()
    [failed] = deliveries(admin, status="FAILED")
    assert (failed["channel"], failed["attempts"], failed["error"]) == ("chat", 1, "HTTP 404")
    assert {"name": "chat", "pending": 0, "failed": 1} in admin.get("integrations").json()
    messages = [entry["message"] for entry in admin.get("notifications").json()["items"]]
    assert "Not sent to chat: Checkout is slow" in messages

    assert admin.post(f"integrations/deliveries/{failed['id']}/retry").json()["status"] == "PENDING"
    assert admin.post(f"integrations/deliveries/{failed['id']}/retry").status_code == 409
    send_messages()
    assert len(others.chat) == 1


def test_it_gives_up_after_the_last_attempt(others, admin, incident_id, monkeypatch):
    monkeypatch.setattr(delivery, "MAX_ATTEMPTS", 2)
    others.errors["chat"] = [httpx.Response(500), httpx.Response(500)]
    send_messages()
    make_due()
    send_messages()
    assert deliveries(admin, status="FAILED")[0]["error"] == "HTTP 500"


def test_a_bug_with_one_message_does_not_stop_the_others(others, admin, incident_id, monkeypatch):
    [chat] = [channel for channel in delivery.channels if channel.name == "chat"]
    send, calls = chat.send, []

    def fail_once(session, message):
        calls.append(message)
        if len(calls) == 1:
            raise KeyError("bug")
        send(session, message)

    monkeypatch.setattr(chat, "send", fail_once)
    change_status(admin, incident_id, "RESOLVED")
    send_messages()
    assert deliveries(admin, status="FAILED")[0]["error"] == "KeyError"
    assert len(others.chat) == 1


def test_secret_addresses_do_not_appear_in_errors(others, admin, incident_id):
    others.errors["chat"] = [httpx.ConnectError("cannot connect to http://chat.test/services/very-secret")]
    send_messages()
    assert "very-secret" not in str(deliveries(admin))


def test_an_unreadable_servicenow_does_not_stop_the_worker(others, incident_id):
    send_messages()
    others.errors["servicenow"] = [httpx.Response(500)]
    read_tickets()


def test_without_settings_nothing_is_stored(admin, incident_id):
    assert deliveries(admin) == []
    assert admin.get("integrations").json() == []


def test_only_admins_see_integrations(operator):
    assert operator.get("integrations").status_code == 403
    assert operator.get("integrations/deliveries").status_code == 403


@pytest.mark.parametrize("values", [{"servicenow_url": "http://x"}, {"webhook_url": "http://x"}])
def test_a_forgotten_secret_stops_the_start(values):
    with pytest.raises(ValidationError, match="needs AMS_"):
        Settings(**values)


def test_a_redirect_is_refused():
    """Following it could lead a message with its signature to a stranger."""
    from ams.integrations.http import call

    answer = httpx.Response(302, headers={"Location": "http://elsewhere.test"})
    with httpx.Client(transport=httpx.MockTransport(lambda request: answer)) as http, pytest.raises(PermanentError):
        call(http, "POST", "http://receiver.test")


# --- Other monitoring systems


def event(status="firing", **values):
    return {"key": "disk-full", "status": status, "service": "warehouse", "title": "Disk full"} | values


def test_any_monitoring_system_can_open_and_end_an_incident(monitoring, viewer):
    assert monitoring.post("monitoring/events", json=event(severity="critical")).status_code == 204
    monitoring.post("monitoring/events", json=event(severity="critical"))
    [incident] = viewer.get("incidents").json()["items"]
    assert (incident["title"], incident["severity"]) == ("Disk full", "CRITICAL")
    assert viewer.get(f"incidents/{incident['id']}/timeline").json()[0]["actor"] == "monitoring"

    monitoring.post("monitoring/events", json=event(status="resolved"))
    assert viewer.get(f"incidents/{incident['id']}").json()["status"] == "RESOLVED"


def test_grafana_alerts(monitoring, viewer):
    alert = {
        "status": "firing",
        "fingerprint": "abc",
        "labels": {"alertname": "TooSlow", "service": "warehouse", "grafana_folder": "Shop"},
        "annotations": {"summary": "Requests are slow"},
        "startsAt": "2026-12-31T10:00:00+01:00",
        "endsAt": "0001-01-01T00:00:00Z",
        "values": {"A": 3},
    }
    assert monitoring.post("monitoring/grafana", json={"receiver": "ams", "alerts": [alert]}).status_code == 204
    assert viewer.get("incidents").json()["items"][0]["title"] == "TooSlow: Requests are slow"


def test_monitoring_needs_its_own_token(anonymous, alertmanager, monitoring, monkeypatch):
    assert anonymous.post("monitoring/events", json=event()).status_code == 401
    assert alertmanager.post("monitoring/events", json=event()).status_code == 401
    monkeypatch.setattr("ams.security.settings.monitoring_token", "")
    assert monitoring.post("monitoring/events", json=event()).status_code == 401
