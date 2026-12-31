"""The tests use a real PostgreSQL and Redis in throwaway containers, never a development database.

Where containers cannot be started (Jenkins), TEST_DATABASE_URL and TEST_REDIS_URL name ready ones.
All data in them is deleted.
"""

import os

import pytest
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

if "TEST_DATABASE_URL" in os.environ:
    os.environ["AMS_DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    os.environ["AMS_REDIS_URL"] = os.environ["TEST_REDIS_URL"]
else:
    postgres = PostgresContainer("postgres:16-alpine", driver="psycopg").start()
    redis_server = RedisContainer("redis:7-alpine").start()
    os.environ["AMS_DATABASE_URL"] = postgres.get_connection_url()
    os.environ["AMS_REDIS_URL"] = (
        f"redis://{redis_server.get_container_host_ip()}:{redis_server.get_exposed_port(6379)}/0"
    )

WEBHOOK_TOKEN = "test-webhook-token-0123456789-0123456789"
MONITORING_TOKEN = "test-monitoring-token-0123456789-0123456789"
AI_KEY = "test-ai-api-key-0123456789-0123456789"
os.environ["AMS_JWT_SECRET"] = "test-jwt-secret-0123456789-0123456789"
os.environ["AMS_ALERT_WEBHOOK_TOKEN"] = WEBHOOK_TOKEN
os.environ["AMS_AI_API_KEY"] = AI_KEY
os.environ["AMS_MONITORING_TOKEN"] = MONITORING_TOKEN

# The application reads its settings when it is imported, so these imports have to come last.
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from ams.database import Base, SessionLocal, engine  # noqa: E402
from ams.main import app  # noqa: E402
from ams.redis_client import redis  # noqa: E402
from ams.security import create_token, hash_password  # noqa: E402
from ams.users.models import Role, User  # noqa: E402

PASSWORD = "correct horse battery"
PASSWORD_HASH = hash_password(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def schema():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_database(schema):
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables}"))
    redis.flushdb()


@pytest.fixture
def session():
    with SessionLocal.begin() as session:
        yield session


def client_for(role: Role) -> TestClient:
    """A client that is signed in as a new user, named after the role: admin@example.com."""
    name = role.lower()
    with SessionLocal.begin() as session:
        user = User(email=f"{name}@example.com", name=name.title(), password_hash=PASSWORD_HASH, role=role)
        session.add(user)
        session.flush()
        client = TestClient(app, base_url="http://test/api/v1/", headers=bearer(create_token(user)))
        client.user_id = str(user.id)
        return client


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def anonymous():
    return TestClient(app, base_url="http://test/api/v1/")


@pytest.fixture
def viewer():
    return client_for(Role.VIEWER)


@pytest.fixture
def operator():
    return client_for(Role.OPERATOR)


@pytest.fixture
def admin():
    return client_for(Role.ADMIN)


@pytest.fixture
def alertmanager():
    return TestClient(app, base_url="http://test/api/v1/", headers=bearer(WEBHOOK_TOKEN))


@pytest.fixture
def monitoring():
    return TestClient(app, base_url="http://test/api/v1/", headers=bearer(MONITORING_TOKEN))


@pytest.fixture
def ai():
    return TestClient(app, base_url="http://test/api/v1/", headers={"X-API-Key": AI_KEY})


@pytest.fixture
def service_id(admin) -> str:
    return admin.post("services", json={"name": "shopsphere-api"}).json()["id"]


@pytest.fixture
def incident_id(admin, service_id) -> str:
    data = {"title": "Checkout is slow", "severity": "WARNING", "service_id": service_id}
    return admin.post("incidents", json=data).json()["id"]
