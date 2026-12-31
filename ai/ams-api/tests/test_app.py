import pytest
from alembic import command
from alembic.config import Config
from conftest import AI_KEY
from sqlalchemy import func, select

from ams import events
from ams.audit.models import AuditLog
from ams.database import SessionLocal
from ams.incidents.models import Incident, Severity
from ams.incidents.service import open_incident
from ams.services.models import Service, ServiceStatus


def test_health(anonymous):
    assert anonymous.get("health").json() == {"status": "UP"}


def test_migrations_match_the_models():
    command.check(Config("alembic.ini"))


def test_api_documentation_is_complete(anonymous):
    routes = anonymous.get("http://test/openapi.json").json()["paths"]
    assert "/api/v1/incidents/{id}/status" in routes
    assert all(operation["tags"] for path in routes.values() for operation in path.values())


def test_requests_have_an_id_and_are_measured_by_route(anonymous):
    path = "ai/incidents/00000000-0000-0000-0000-000000000000/context"
    response = anonymous.get(path, headers={"X-API-Key": AI_KEY})
    assert response.status_code == 404
    assert response.headers["X-Request-Id"]
    metrics = anonymous.get("http://test/metrics").text
    assert 'route="/ai/incidents/{id}/context",status="404"' in metrics
    assert "00000000" not in metrics


def test_a_failing_subscriber_undoes_the_change(session, monkeypatch):
    def fail(session, event):
        raise RuntimeError

    monkeypatch.setattr(events, "subscribers", [*events.subscribers, fail])
    with SessionLocal.begin() as setup:
        setup.add(Service(name="shop", status=ServiceStatus.UP, description="", owner=""))
    with pytest.raises(RuntimeError), SessionLocal.begin() as failing:
        service_id = failing.scalar(select(Service.id))
        open_incident(failing, "test", title="Broken", severity=Severity.INFO, service_id=service_id)
    assert session.scalar(select(func.count()).select_from(Incident)) == 0
    assert session.scalar(select(func.count()).select_from(AuditLog)) == 0
