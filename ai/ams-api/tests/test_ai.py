ANALYSIS = {
    "model": "test-model",
    "summary": "The database is slow",
    "evidence": ["p95 rose to 2 s at 10:00"],
    "possible_causes": [{"cause": "Missing index", "confidence": 0.8}],
    "next_steps": ["Look at the slow queries"],
}


def test_the_ai_backend_finds_reads_and_analyses_an_incident(ai, operator, incident_id):
    assert [incident["id"] for incident in ai.get("ai/incidents").json()] == [incident_id]

    context = ai.get(f"ai/incidents/{incident_id}/context").json()
    assert context["service"]["name"] == "shopsphere-api"
    assert context["timeline"][0]["action"] == "incident.opened"

    assert ai.post(f"ai/incidents/{incident_id}/analyses", json=ANALYSIS).status_code == 201
    assert ai.get("ai/incidents").json() == []

    [analysis] = operator.get(f"incidents/{incident_id}").json()["analyses"]
    assert ANALYSIS.items() <= analysis.items()
    assert operator.get(f"incidents/{incident_id}/timeline").json()[-1]["actor"] == "ai"


def test_context_contains_earlier_incidents_with_their_analyses(ai, operator, service_id, incident_id):
    ai.post(f"ai/incidents/{incident_id}/analyses", json=ANALYSIS)
    operator.post(f"incidents/{incident_id}/status", json={"status": "RESOLVED"})
    data = {"title": "Slow again", "severity": "WARNING", "service_id": service_id}
    new_id = operator.post("incidents", json=data).json()["id"]

    [earlier] = ai.get(f"ai/incidents/{new_id}/context").json()["earlier_incidents"]
    assert earlier["analyses"][0]["summary"] == "The database is slow"


def test_confidence_is_between_0_and_1(ai, incident_id):
    wrong = ANALYSIS | {"possible_causes": [{"cause": "x", "confidence": 80}]}
    assert ai.post(f"ai/incidents/{incident_id}/analyses", json=wrong).status_code == 422


def test_the_ai_key_opens_only_the_ai_routes(ai, anonymous, admin):
    assert ai.get("incidents").status_code == 401
    assert ai.get("users").status_code == 401
    assert admin.get("ai/incidents").status_code == 401
    assert anonymous.get("ai/incidents", headers={"X-API-Key": "wrong"}).status_code == 401


ACTION = {"title": "Restart the API", "reason": "All database connections are in use", "risk": "HIGH"}


def test_an_investigation_is_stored_as_a_whole(ai, operator, incident_id):
    url = f"ai/incidents/{incident_id}/investigation"
    wrong = {"analysis": ANALYSIS, "actions": [ACTION | {"risk": "EXTREME"}]}
    assert ai.post(url, json=wrong).status_code == 422
    assert operator.get(f"incidents/{incident_id}").json()["analyses"] == []

    assert ai.post(url, json={"analysis": ANALYSIS, "actions": [ACTION]}).status_code == 201
    assert len(operator.get(f"incidents/{incident_id}").json()["analyses"]) == 1
    assert operator.get("actions").json()["items"][0]["title"] == "Restart the API"


def test_context_contains_earlier_decisions(ai, operator, service_id, incident_id):
    ai.post(f"ai/incidents/{incident_id}/actions", json=ACTION | {"title": "Nobody has decided this one"})
    action_id = ai.post(f"ai/incidents/{incident_id}/actions", json=ACTION).json()["id"]
    operator.post(f"actions/{action_id}/decision", json={"status": "REJECTED", "comment": "Too risky"})
    operator.post(f"incidents/{incident_id}/status", json={"status": "RESOLVED"})
    data = {"title": "Slow again", "severity": "WARNING", "service_id": service_id}
    new_id = operator.post("incidents", json=data).json()["id"]

    [decision] = ai.get(f"ai/incidents/{new_id}/context").json()["earlier_decisions"]
    assert (decision["title"], decision["status"], decision["comment"]) == ("Restart the API", "REJECTED", "Too risky")


def test_finished_incidents_contain_what_people_did(ai, operator, incident_id):
    assert ai.get("ai/incidents/finished").json() == []
    ai.post(f"ai/incidents/{incident_id}/analyses", json=ANALYSIS | {"sources": ["Runbook: Slow shop"]})
    action_id = ai.post(f"ai/incidents/{incident_id}/actions", json=ACTION | {"risk": "LOW"}).json()["id"]
    operator.post(f"actions/{action_id}/decision", json={"status": "APPROVED"})
    operator.post(f"incidents/{incident_id}/comments", json={"text": "The report blocked the table"})
    operator.post(f"incidents/{incident_id}/status", json={"status": "RESOLVED", "comment": "Stopped the report"})

    [finished] = ai.get("ai/incidents/finished").json()
    assert finished["notes"] == ["The report blocked the table", "Stopped the report"]
    assert finished["decisions"][0]["status"] == "APPROVED"
    assert finished["analyses"][0]["sources"] == ["Runbook: Slow shop"]
