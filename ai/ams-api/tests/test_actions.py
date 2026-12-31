import pytest

ACTION = {"title": "Restart the API", "reason": "All database connections are in use", "risk": "HIGH"}


@pytest.fixture
def action_id(ai, operator, incident_id):
    return ai.post(f"ai/incidents/{incident_id}/actions", json=ACTION).json()["id"]


def test_a_proposed_action_waits_for_a_person(operator, action_id, incident_id):
    [action] = operator.get("actions", params={"status": "PENDING"}).json()["items"]
    assert ACTION.items() <= action.items()
    assert action["incident"] == {"id": incident_id, "title": "Checkout is slow"}
    assert operator.get("notifications").json()["items"][0]["message"] == "Approval needed: Restart the API"


def test_an_operator_decides_once(operator, action_id, incident_id):
    decided = operator.post(f"actions/{action_id}/decision", json={"status": "REJECTED", "comment": "Too risky"}).json()
    assert (decided["status"], decided["decided_by"]) == ("REJECTED", "operator@example.com")
    assert operator.post(f"actions/{action_id}/decision", json={"status": "APPROVED"}).status_code == 409

    last = operator.get(f"incidents/{incident_id}/timeline").json()[-1]
    assert last["action"] == "incident.action_decided"
    assert last["details"] == {"title": "Restart the API", "status": "REJECTED", "comment": "Too risky"}


def test_neither_viewers_nor_the_ai_can_decide(viewer, ai, action_id):
    decision = {"status": "APPROVED"}
    assert viewer.get("actions").json()["total"] == 1
    assert viewer.post(f"actions/{action_id}/decision", json=decision).status_code == 403
    assert ai.post(f"actions/{action_id}/decision", json=decision).status_code == 401


def test_pending_is_not_a_decision(operator, action_id):
    assert operator.post(f"actions/{action_id}/decision", json={"status": "PENDING"}).status_code == 422
