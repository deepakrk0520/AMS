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
