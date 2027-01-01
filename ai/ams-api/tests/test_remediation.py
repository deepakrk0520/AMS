"""Docker is simulated at the network level. The executor in front of it is the real one."""

import json
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from ams.actions.models import ProposedAction
from ams.config import settings
from ams.database import SessionLocal
from ams.remediation import runner
from ams.remediation.executor import Executor
from ams.remediation.models import Remediation
from ams.tasks import advance_remediations
from ams_executor.app import Settings, create_app

KEY = "test-executor-key-0123456789-0123456789"
ANALYSIS = {
    "model": "test-model",
    "summary": "The API hangs",
    "evidence": [],
    "possible_causes": [{"cause": "Deadlock", "confidence": 0.9}],
    "next_steps": [],
    "causal_chain": ["Deadlock in the pool", "Requests wait", "Checkout is slow"],
}
RESTART = {
    "kind": "RESTART",
    "target": "order-service",
    "title": "Restart the API",
    "reason": "It hangs",
    "risk": "LOW",
}
SCALE = RESTART | {"kind": "SCALE", "title": "More CPU for the API"}


class FakeDocker:
    def __init__(self) -> None:
        self.health = "healthy"
        self.nano_cpus = 2_000_000_000
        self.changes = []
        self.error = None  # is raised after the change, like a lost answer

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/containers/json"):
            wanted = json.loads(request.url.params["filters"])["label"]
            assert wanted == ["com.docker.compose.project=test", "com.docker.compose.service=order-service"]
            return httpx.Response(200, json=[{"Id": "c1"}])
        if path.endswith("/containers/c1/json"):
            state = {"Running": True, "StartedAt": "2026-12-31T10:00:00Z", "Health": {"Status": self.health}}
            return httpx.Response(200, json={"State": state, "HostConfig": {"NanoCpus": self.nano_cpus}})
        if path.endswith("/restart"):
            self.changes.append("restart")
        else:
            self.nano_cpus = json.loads(request.content)["NanoCpus"]
            self.changes.append(self.nano_cpus / 1e9)
        if self.error:
            raise self.error
        return httpx.Response(204)


@pytest.fixture
def docker():
    return FakeDocker()


@pytest.fixture
def hands(docker):
    http = httpx.Client(transport=httpx.MockTransport(docker), base_url="http://docker")
    app = create_app(Settings(key=KEY, project="test", targets={"order-service": "order-service"}, max_cpus=4), http)
    return TestClient(app, headers={"Authorization": f"Bearer {KEY}"}, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def switched_on(monkeypatch, hands):
    monkeypatch.setattr(settings, "remediation_enabled", True)
    monkeypatch.setattr(runner, "executor", Executor(hands))


@pytest.fixture
def incident(alertmanager, viewer):
    """With an alert that is firing."""
    send_alert(alertmanager, "firing")
    return viewer.get("incidents").json()["items"][0]["id"]


def send_alert(alertmanager, status, service="order-service", name="ServiceHangs", starts_at="2026-12-31T10:00:00Z"):
    alert = {
        "status": status,
        "fingerprint": f"{service}/{name}",
        "labels": {"alertname": name, "service": service, "severity": "critical"},
        "annotations": {},
        "startsAt": starts_at,
        "endsAt": "2026-12-31T11:00:00Z",
    }
    assert alertmanager.post("alerts/webhook", json={"alerts": [alert]}).status_code == 204


@pytest.fixture
def approve(ai, admin, incident):
    def approve(action=RESTART, expected=200, incident=incident):
        body = {"analysis": ANALYSIS, "actions": [action]}
        assert ai.post(f"ai/incidents/{incident}/investigation", json=body).status_code == 201
        id = admin.get("actions").json()["items"][0]["id"]
        response = admin.post(f"actions/{id}/decision", json={"status": "APPROVED", "comment": "Yes"})
        assert response.status_code == expected, response.text
        return id

    return approve


def pass_time(**time):
    with SessionLocal.begin() as session:
        session.execute(update(Remediation).values(status_since=Remediation.status_since - timedelta(**time)))


def state(client):
    remediation = client.get("actions").json()["items"][0]["remediation"]
    return remediation and (remediation["status"], remediation["detail"])


# --- The usual way


def test_an_approved_restart_is_carried_out_and_checked(approve, docker, admin, alertmanager, incident):
    approve()
    assert state(admin) == ("QUEUED", "")
    advance_remediations()
    assert (docker.changes, state(admin)[0]) == (["restart"], "VERIFYING")

    pass_time(minutes=1)
    advance_remediations()
    assert state(admin)[0] == "VERIFYING"  # the alert is still firing
    send_alert(alertmanager, "resolved")
    advance_remediations()
    assert state(admin)[0] == "SUCCEEDED"
    assert docker.changes == ["restart"]

    steps = [entry["action"] for entry in admin.get(f"incidents/{incident}/timeline").json()]
    assert [step for step in steps if "remediation" in step] == [
        "incident.remediation_queued",
        "incident.remediation_moved",
        "incident.remediation_moved",
        "incident.remediation_finished",
    ]
    [result] = admin.get("remediations/report").json()["results"]
    assert (result["kind"], result["status"], result["count"]) == ("RESTART", "SUCCEEDED", 1)
    assert admin.get("remediations").json()["total"] == 1


def test_more_cpu_is_taken_back_if_it_does_not_help(approve, docker, admin):
    approve(SCALE)
    advance_remediations()
    assert docker.nano_cpus == 3_000_000_000
    pass_time(minutes=11)
    advance_remediations()
    assert state(admin) == ("ROLLING_BACK", "Still firing: ServiceHangs")
    advance_remediations()
    assert state(admin) == ("ROLLED_BACK", "It did not help. Still firing: ServiceHangs")
    assert docker.nano_cpus == 2_000_000_000


def test_a_restart_that_does_not_help_needs_a_person(approve, docker, admin):
    approve()
    advance_remediations()
    docker.health = "starting"
    pass_time(minutes=11)
    advance_remediations()
    assert state(admin) == ("FAILED", "The container is not healthy")
    messages = [entry["message"] for entry in admin.get("notifications").json()["items"]]
    assert any(message.startswith("The repair did not work, please look") for message in messages)


# --- Failures


def test_a_lost_answer_does_not_lead_to_a_second_restart(approve, docker, admin):
    docker.error = httpx.ReadTimeout("lost")
    approve()
    advance_remediations()
    assert state(admin)[0] == "VERIFYING"
    advance_remediations()
    assert docker.changes == ["restart"]


def test_a_crash_in_the_middle_does_not_lead_to_a_second_restart(approve, docker, admin, monkeypatch):
    def crash(*_):
        raise SystemExit

    approve()
    monkeypatch.setattr(runner, "run", crash)
    with pytest.raises(SystemExit):
        advance_remediations()
    monkeypatch.undo()
    monkeypatch.setattr(settings, "remediation_enabled", True)
    assert state(admin)[0] == "RUNNING"
    pass_time(minutes=3)
    with SessionLocal() as session:
        id = session.query(Remediation.id).scalar()
    runner.advance(id, None)
    assert state(admin) == ("VERIFYING", "The worker was interrupted")
    assert docker.changes == []


def test_taking_back_is_repeated_until_it_works(approve, docker, admin):
    approve(SCALE)
    advance_remediations()
    pass_time(minutes=11)
    advance_remediations()
    docker.error = httpx.ConnectError("down")
    advance_remediations()
    assert state(admin)[0] == "ROLLING_BACK"
    pass_time(minutes=11)
    advance_remediations()
    assert state(admin)[0] == "FAILED"


def test_without_a_limit_there_cannot_be_more_cpu(approve, docker, admin):
    docker.nano_cpus = 0
    approve(SCALE)
    advance_remediations()
    assert state(admin) == ("ABORTED", "The container has no CPU limit, so it cannot get more")


def test_the_executor_has_a_highest_value(approve, docker, admin):
    docker.nano_cpus = 3_000_000_000
    approve(SCALE)
    advance_remediations()
    assert state(admin) == ("ABORTED", "The executor refuses: At most 4.0 CPUs are allowed")
    assert docker.changes == []


# --- What must not run


def test_switched_off_means_that_people_do_it(approve, admin, monkeypatch):
    monkeypatch.setattr(settings, "remediation_enabled", False)
    approve()
    assert admin.get("actions").json()["items"][0]["command"] is None
    assert state(admin) is None


@pytest.mark.parametrize(
    "change", [{"target": "shopsphere-web"}, {"target": "postgres"}, {"target": None}, {"kind": "DATA"}]
)
def test_only_known_actions_for_this_service_run(approve, admin, change):
    """shopsphere-web is on the list, but it has nothing to do with this incident."""
    approve(RESTART | change)
    assert state(admin) is None


def test_a_service_that_ours_depends_on_may_be_changed(approve, admin, incident):
    service = admin.get(f"incidents/{incident}").json()["service"]
    data = {"name": service["name"], "depends_on": ["shopsphere-web"]}
    assert admin.put(f"services/{service['id']}", json=data).status_code == 200
    approve(RESTART | {"target": "shopsphere-web"})
    assert state(admin)[0] == "QUEUED"


def test_switching_off_stops_what_has_not_started(approve, docker, admin, monkeypatch):
    approve()
    monkeypatch.setattr(settings, "remediation_enabled", False)
    advance_remediations()
    assert state(admin) == ("ABORTED", "Remediation is switched off")
    assert docker.changes == []


def test_nothing_runs_after_the_end_of_the_incident(approve, docker, admin, alertmanager):
    approve()
    send_alert(alertmanager, "resolved")
    advance_remediations()
    assert state(admin) == ("ABORTED", "The incident is over")
    assert docker.changes == []


def test_an_old_approval_does_not_run(approve, docker, admin):
    approve()
    pass_time(minutes=6)
    advance_remediations()
    assert state(admin)[0] == "ABORTED"
    assert docker.changes == []


def test_one_at_a_time_and_two_per_hour(approve, docker, admin):
    approve()
    approve(SCALE, expected=409)
    for _ in range(2):
        advance_remediations()
        pass_time(minutes=11)
        advance_remediations()
        with SessionLocal.begin() as session:
            session.execute(update(ProposedAction).values(status="REJECTED").where(ProposedAction.status == "PENDING"))
        if len(docker.changes) < 2:
            approve()
    assert docker.changes == ["restart", "restart"]
    approve(expected=409)


# --- The executor alone


def test_the_executor_trusts_nobody(hands):
    assert hands.post("/targets/postgres/restart").status_code == 403
    assert hands.post("/targets/order-service/cpus", json={"cpus": 0.1}).status_code == 422
    assert hands.post("/targets/order-service/restart", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert hands.post("/targets/order-service/stop").status_code == 404


# --- Root cause and experience


def test_a_problem_of_a_dependency_is_the_first_suspect(alertmanager, admin, ai, incident):
    service = admin.get(f"incidents/{incident}").json()["service"]
    admin.put(f"services/{service['id']}", json={"name": service["name"], "depends_on": ["postgres"]})
    send_alert(alertmanager, "firing", "payments", "Slow", "2026-12-31T09:50:00Z")
    send_alert(alertmanager, "firing", "postgres", "DiskFull", "2026-12-31T09:58:00Z")
    send_alert(alertmanager, "firing", "mail", "Down", "2026-12-31T09:00:00Z")  # too long ago
    hints = admin.get(f"incidents/{incident}/root-cause").json()
    assert [(s["service"], s["is_dependency"], s["minutes_before"]) for s in hints["suspects"]] == [
        ("postgres", True, 2.0),
        ("payments", False, 10.0),
    ]
    assert ai.get(f"ai/incidents/{incident}/context").json()["root_cause_hints"] == hints


def test_dependencies_may_form_a_circle(admin, ai, incident):
    service = admin.get(f"incidents/{incident}").json()["service"]
    admin.put(f"services/{service['id']}", json={"name": service["name"], "depends_on": ["a"]})
    admin.post("services", json={"name": "a", "depends_on": [service["name"], "b"]})
    assert admin.get(f"incidents/{incident}/root-cause").status_code == 200


def test_problems_that_come_back_are_recognised(alertmanager, admin, incident):
    send_alert(alertmanager, "resolved")
    send_alert(alertmanager, "firing", starts_at="2026-12-31T12:00:00Z")
    [new] = admin.get("incidents", params={"status": "OPEN"}).json()["items"]
    pattern = admin.get(f"incidents/{new['id']}/root-cause").json()["pattern"]
    assert (pattern["alerts"], pattern["earlier_occurrences"]) == (["ServiceHangs"], 1)
    [frequent] = admin.get("remediations/report").json()["patterns"]
    assert (frequent["alert"], frequent["incidents"]) == ("ServiceHangs", 2)


def test_experience_is_part_of_the_recommendation(approve, ai, admin, incident):
    approve()
    advance_remediations()
    pass_time(minutes=11)
    advance_remediations()  # it did not help
    options = ai.get(f"ai/incidents/{incident}/context").json()["runnable_actions"]
    assert [(option["kind"], option["tried"], option["helped"]) for option in options] == [
        ("RESTART", 1, 0),
        ("SCALE", 0, 0),
    ]
    ai.post(f"ai/incidents/{incident}/actions", json=RESTART)
    assert "It did not help the last time: +20" in admin.get("actions").json()["items"][0]["risk_reasons"]


def test_the_chain_of_causes_is_stored(approve, admin, incident):
    approve()
    [analysis] = admin.get(f"incidents/{incident}").json()["analyses"]
    assert analysis["causal_chain"] == ANALYSIS["causal_chain"]
