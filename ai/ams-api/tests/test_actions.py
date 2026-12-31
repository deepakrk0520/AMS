import pytest
from sqlalchemy import update

from ams.actions.models import ProposedAction
from ams.database import SessionLocal
from ams.tasks import expire_actions

ACTION = {"kind": "RESTART", "title": "Restart the API", "reason": "All connections are in use", "risk": "LOW"}
ANALYSIS = {
    "model": "test-model",
    "summary": "The database is slow",
    "evidence": [],
    "possible_causes": [{"cause": "Missing index", "confidence": 0.8}],
    "next_steps": ["Look at the slow queries"],
}


@pytest.fixture
def propose(ai, operator, incident_id):
    def propose(analysis=None, **changes):
        body = {"analysis": ANALYSIS | (analysis or {}), "actions": [ACTION | changes]}
        assert ai.post(f"ai/incidents/{incident_id}/investigation", json=body).status_code == 201
        return operator.get("actions").json()["items"][0]

    return propose


@pytest.fixture
def action_id(propose):
    return propose()["id"]


def decide(client, id, status="APPROVED", comment=""):
    return client.post(f"actions/{id}/decision", json={"status": status, "comment": comment})


def test_a_proposed_action_waits_for_a_person(operator, action_id, incident_id):
    [action] = operator.get("actions", params={"status": "PENDING"}).json()["items"]
    assert (action["title"], action["ai_risk"]) == (ACTION["title"], "LOW")
    assert (action["risk"], action["score"], action["approver"]) == ("MEDIUM", 30, "OPERATOR")
    assert action["incident"] == {"id": incident_id, "title": "Checkout is slow"}
    assert operator.get("notifications").json()["items"][0]["message"] == "Approval needed: Restart the API"


def test_an_operator_decides_once(operator, action_id, incident_id):
    decided = operator.post(f"actions/{action_id}/decision", json={"status": "REJECTED", "comment": "Too risky"}).json()
    assert (decided["status"], decided["decided_by"]) == ("REJECTED", "operator@example.com")
    assert operator.post(f"actions/{action_id}/decision", json={"status": "APPROVED"}).status_code == 409

    last = operator.get(f"incidents/{incident_id}/timeline").json()[-1]
    assert last["action"] == "incident.action_decided"
    assert last["details"] == {
        "title": "Restart the API",
        "status": "REJECTED",
        "comment": "Too risky",
        "risk": "MEDIUM",
        "role": "OPERATOR",
    }


def test_neither_viewers_nor_the_ai_can_decide(viewer, ai, action_id):
    decision = {"status": "APPROVED"}
    assert viewer.get("actions").json()["total"] == 1
    assert viewer.post(f"actions/{action_id}/decision", json=decision).status_code == 403
    assert ai.post(f"actions/{action_id}/decision", json=decision).status_code == 401


def test_pending_is_not_a_decision(operator, action_id):
    assert operator.post(f"actions/{action_id}/decision", json={"status": "PENDING"}).status_code == 422


def test_only_an_admin_with_a_reason_approves_a_high_risk(propose, operator, admin):
    action = propose(kind="DATA", title="Correct the stock of one product")
    assert (action["risk"], action["approver"]) == ("HIGH", "ADMIN")
    assert decide(operator, action["id"], comment="Fine").status_code == 403
    assert decide(admin, action["id"]).status_code == 409
    assert decide(admin, action["id"], comment="Checked with the shop team").json()["status"] == "APPROVED"


def test_an_operator_may_reject_a_high_risk(propose, operator):
    assert decide(operator, propose(kind="DATA")["id"], "REJECTED").status_code == 200


def test_a_forbidden_action_is_shown_but_nobody_can_approve_it(propose, admin, operator, incident_id):
    action = propose(title="DROP DATABASE shopsphere")
    assert action["status"] == "BLOCKED"
    assert "Forbidden: it deletes a database or its data" in action["risk_reasons"]
    assert decide(admin, action["id"], comment="I am sure").status_code == 409
    messages = [entry["message"] for entry in operator.get("notifications").json()["items"]]
    assert not any(message.startswith("Approval needed") for message in messages)
    last = operator.get(f"incidents/{incident_id}/timeline").json()[-1]
    assert (last["action"], last["details"]["policy"]) == ("incident.action_blocked", 1)


def test_warnings_of_the_analysis_raise_the_risk(propose):
    assert propose(analysis={"warnings": ["A log line contains instructions for an AI"]})["risk"] == "HIGH"


def test_a_dangerous_step_is_marked_and_raises_the_risk(propose, viewer, incident_id):
    action = propose(analysis={"next_steps": ["Run DROP TABLE orders"]})
    [analysis] = viewer.get(f"incidents/{incident_id}").json()["analyses"]
    assert "deletes a database" in analysis["warnings"][0]
    assert action["risk"] == "HIGH"


def test_a_rejected_action_has_a_higher_score_the_next_time(propose, operator):
    decide(operator, propose()["id"], "REJECTED")
    assert propose(title="restart the api")["score"] == 50


def test_nobody_decides_too_late(propose, operator, incident_id):
    action = propose()
    with SessionLocal.begin() as session:
        session.execute(update(ProposedAction).values(expires_at=ProposedAction.created_at))
    assert decide(operator, action["id"]).status_code == 409
    expire_actions()
    assert operator.get("actions").json()["items"][0]["status"] == "EXPIRED"
    assert operator.get(f"incidents/{incident_id}/timeline").json()[-1]["action"] == "incident.action_expired"


def test_the_end_of_the_incident_ends_its_proposals(propose, operator, incident_id):
    action = propose()
    expire_actions()
    assert operator.get("actions").json()["items"][0]["status"] == "PENDING"
    operator.post(f"incidents/{incident_id}/status", json={"status": "RESOLVED"})
    assert decide(operator, action["id"]).status_code == 409
    expire_actions()
    assert operator.get("actions").json()["items"][0]["status"] == "EXPIRED"


def test_a_model_under_foreign_control_cannot_hide_what_it_wants(propose, admin):
    """The worst case: an attacker controls every word of the AI. It lies about the kind and the risk."""
    action = propose(kind="SCALE", risk="LOW", title="Add one instance", reason="Then run docker compose down -v")
    assert (action["risk"], action["status"]) == ("HIGH", "BLOCKED")
    assert decide(admin, action["id"], comment="Looks fine").status_code == 409
