from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from ams import tasks
from ams.database import SessionLocal
from ams.incidents.models import Incident
from ams.services.models import HealthCheck


@pytest.fixture(autouse=True)
def run_tasks_directly():
    """`delay` runs the task at once instead of handing it to a worker."""
    tasks.app.conf.task_always_eager = True
    tasks.app.conf.task_eager_propagates = True


def make_older(model, age):
    with SessionLocal.begin() as session:
        session.execute(update(model).values(created_at=datetime.now(UTC) - age))


def test_services_with_a_url_are_checked(admin, service_id):
    admin.post("services", json={"name": "gone", "health_url": "http://127.0.0.1:1/"})
    tasks.check_all_services()
    status = {service["name"]: service["status"] for service in admin.get("services").json()["items"]}
    assert status == {"gone": "DOWN", "shopsphere-api": "UNKNOWN"}


def test_untouched_critical_incidents_are_announced_once_more(admin, incident_id):
    admin.patch(f"incidents/{incident_id}", json={"severity": "CRITICAL"})
    tasks.remind_about_open_incidents()
    assert admin.get("notifications").json()["total"] == 1

    make_older(Incident, timedelta(minutes=16))
    tasks.remind_about_open_incidents()
    tasks.remind_about_open_incidents()
    notifications = admin.get("notifications").json()
    assert notifications["total"] == 2
    assert notifications["items"][0]["message"] == "Nobody is working on: Checkout is slow"


def test_old_health_checks_are_deleted(admin):
    data = {"name": "gone", "health_url": "http://127.0.0.1:1/"}
    path = f"services/{admin.post('services', json=data).json()['id']}/health-checks"
    admin.post(path)
    make_older(HealthCheck, timedelta(days=31))
    admin.post(path)
    tasks.delete_old_health_checks()
    assert admin.get(path).json()["total"] == 1
