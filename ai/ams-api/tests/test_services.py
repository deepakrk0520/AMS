from http.server import BaseHTTPRequestHandler
from socketserver import TCPServer
from threading import Thread

import pytest


@pytest.fixture
def health_server():
    """A small web server. Its answer can be changed with `answer`."""

    class Handler(BaseHTTPRequestHandler):
        answer = 200

        def do_GET(self):
            self.send_response(Handler.answer)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = TCPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{server.server_address[1]}/health"
    yield Handler
    server.shutdown()


def test_admin_manages_services(admin):
    created = admin.post("services", json={"name": "redis", "owner": "Platform"}).json()
    assert (created["status"], created["owner"]) == ("UNKNOWN", "Platform")
    assert admin.post("services", json={"name": "redis"}).status_code == 409

    path = f"services/{created['id']}"
    assert admin.put(path, json={"name": "redis", "owner": "Shop"}).json()["owner"] == "Shop"
    assert admin.delete(path).status_code == 204
    assert admin.get(path).status_code == 404


def test_a_service_with_incidents_cannot_be_deleted(admin, service_id, incident_id):
    assert admin.delete(f"services/{service_id}").status_code == 409


def test_health_check_records_status_and_history(admin, health_server):
    data = {"name": "shop", "health_url": health_server.url}
    path = f"services/{admin.post('services', json=data).json()['id']}"

    assert admin.post(f"{path}/health-checks").json()["status"] == "UP"
    health_server.answer = 503
    assert admin.post(f"{path}/health-checks").json()["detail"] == "HTTP 503"

    assert admin.get(path).json()["status"] == "DOWN"
    history = admin.get(f"{path}/health-checks").json()["items"]
    assert [check["status"] for check in history] == ["DOWN", "UP"]
    assert admin.get("services", params={"status": "DOWN"}).json()["total"] == 1


def test_an_unreachable_service_is_down(admin):
    data = {"name": "gone", "health_url": "http://127.0.0.1:1/"}
    path = f"services/{admin.post('services', json=data).json()['id']}"
    check = admin.post(f"{path}/health-checks").json()
    assert (check["status"], check["detail"]) == ("DOWN", "ConnectError")


def test_a_service_without_url_cannot_be_checked(admin, service_id):
    assert admin.post(f"services/{service_id}/health-checks").status_code == 409
