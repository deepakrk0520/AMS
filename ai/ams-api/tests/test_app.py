from alembic import command
from alembic.config import Config


def test_health(anonymous):
    assert anonymous.get("health").json() == {"status": "UP"}


def test_migrations_match_the_models():
    command.check(Config("alembic.ini"))


def test_api_documentation_is_complete(anonymous):
    routes = anonymous.get("http://test/openapi.json").json()["paths"]
    assert "/api/v1/incidents/{id}/status" in routes
    assert all(operation["tags"] for path in routes.values() for operation in path.values())
