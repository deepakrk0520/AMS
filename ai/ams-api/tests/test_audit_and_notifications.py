import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


def test_the_audit_log_shows_who_changed_what(admin, service_id):
    [entry] = admin.get("audit-logs", params={"entity_id": service_id}).json()["items"]
    assert (entry["actor"], entry["action"]) == ("admin@example.com", "service.created")
    assert entry["details"]["name"] == "shopsphere-api"


def test_a_refused_change_leaves_no_trace(admin, service_id, incident_id):
    before = admin.get("audit-logs").json()["total"]
    admin.delete(f"services/{service_id}")
    assert admin.get("audit-logs").json()["total"] == before


@pytest.mark.parametrize("statement", ["UPDATE audit_logs SET actor = 'x'", "DELETE FROM audit_logs"])
def test_audit_logs_cannot_be_changed(session, service_id, statement):
    with pytest.raises(DBAPIError, match="audit logs cannot be changed"), session.begin_nested():
        session.execute(text(statement))


def test_operators_hear_about_new_incidents_but_viewers_do_not(operator, viewer, incident_id):
    [notification] = operator.get("notifications", params={"unread": True}).json()["items"]
    assert notification["message"] == "WARNING incident: Checkout is slow"
    assert notification["incident_id"] == incident_id
    assert viewer.get("notifications").json()["total"] == 0

    assert operator.post("notifications/read").status_code == 204
    assert operator.get("notifications", params={"unread": True}).json()["total"] == 0
    assert operator.get("notifications").json()["total"] == 1


def test_an_assigned_user_is_told(admin, operator, incident_id):
    admin.patch(f"incidents/{incident_id}", json={"assignee_id": operator.user_id})
    newest = operator.get("notifications").json()["items"][0]
    assert newest["message"] == "Assigned to you: Checkout is slow"
