from concurrent.futures import ThreadPoolExecutor

START = "2026-12-31T10:00:00Z"
NOT_ENDED = "0001-01-01T00:00:00Z"


def alert(name="SlowResponses", status="firing", severity="warning", service="shopsphere-api", starts_at=START):
    """One alert in the format of Alertmanager."""
    return {
        "status": status,
        "fingerprint": f"{service}-{name}",
        "labels": {"alertname": name, "severity": severity, "service": service},
        "annotations": {"summary": f"{name} happened"},
        "startsAt": starts_at,
        "endsAt": "2026-12-31T10:05:00Z" if status == "resolved" else NOT_ENDED,
        "generatorURL": "http://prometheus:9090",
    }


def send(alertmanager, *alerts):
    response = alertmanager.post("alerts/webhook", json={"version": "4", "alerts": list(alerts)})
    assert response.status_code == 204


def incidents(client):
    return client.get("incidents").json()["items"]


def test_an_alert_opens_an_incident_and_registers_its_service(alertmanager, viewer):
    send(alertmanager, alert())
    [incident] = incidents(viewer)
    assert incident["title"] == "SlowResponses: SlowResponses happened"
    assert (incident["status"], incident["severity"]) == ("OPEN", "WARNING")
    assert incident["service"]["name"] == "shopsphere-api"


def test_repeated_messages_change_nothing(alertmanager, viewer):
    send(alertmanager, alert())
    send(alertmanager, alert())
    [incident] = incidents(viewer)
    assert len(viewer.get(f"incidents/{incident['id']}").json()["alerts"]) == 1


def test_alerts_of_one_service_share_an_incident(alertmanager, viewer):
    send(
        alertmanager,
        alert(),
        alert("HighErrorRate", severity="critical"),
        alert("RedisDown", service="redis"),
    )
    found = {incident["service"]["name"]: incident for incident in incidents(viewer)}
    assert found.keys() == {"shopsphere-api", "redis"}
    assert found["shopsphere-api"]["severity"] == "CRITICAL"


def test_the_incident_ends_with_its_last_alert(alertmanager, viewer):
    send(alertmanager, alert(), alert("HighErrorRate"))
    send(alertmanager, alert(status="resolved"))
    assert incidents(viewer)[0]["status"] == "OPEN"
    send(alertmanager, alert("HighErrorRate", status="resolved"))
    assert incidents(viewer)[0]["status"] == "RESOLVED"


def test_the_same_alert_later_opens_a_new_incident(alertmanager, viewer):
    send(alertmanager, alert())
    send(alertmanager, alert(status="resolved"))
    send(alertmanager, alert(starts_at="2026-12-31T12:00:00Z"))
    assert [incident["status"] for incident in incidents(viewer)] == ["OPEN", "RESOLVED"]


def test_a_changed_start_time_does_not_count_as_a_second_alert(alertmanager, viewer):
    """This can happen when Prometheus restarts during a problem."""
    send(alertmanager, alert())
    send(alertmanager, alert(starts_at="2026-12-31T10:02:00Z"))
    send(alertmanager, alert(status="resolved", starts_at="2026-12-31T10:02:00Z"))
    assert [incident["status"] for incident in incidents(viewer)] == ["RESOLVED"]


def test_a_late_repetition_does_not_open_the_incident_again(alertmanager, viewer):
    send(alertmanager, alert())
    send(alertmanager, alert(status="resolved"))
    send(alertmanager, alert())
    assert [incident["status"] for incident in incidents(viewer)] == ["RESOLVED"]


def test_simultaneous_alerts_still_open_only_one_incident(alertmanager, viewer, service_id):
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda number: send(alertmanager, alert(f"Alert{number}")), range(8)))
    [incident] = incidents(viewer)
    assert len(viewer.get(f"incidents/{incident['id']}").json()["alerts"]) == 8


def test_only_alertmanager_may_send_alerts(anonymous, admin):
    assert anonymous.post("alerts/webhook", json={"alerts": []}).status_code == 401
    assert admin.post("alerts/webhook", json={"alerts": []}).status_code == 401
