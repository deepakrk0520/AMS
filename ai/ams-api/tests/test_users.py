import jwt
import pytest
from conftest import PASSWORD, bearer

from ams.config import settings


def login(client, email="operator@example.com", password=PASSWORD):
    return client.post("auth/login", data={"username": email, "password": password})


def test_login_gives_a_token_that_works(anonymous, operator):
    token = login(anonymous, " Operator@Example.com ").json()["access_token"]
    me = anonymous.get("auth/me", headers=bearer(token)).json()
    assert (me["email"], me["role"]) == ("operator@example.com", "OPERATOR")
    assert "password_hash" not in me


def test_wrong_password_and_unknown_email_look_the_same(anonymous, operator):
    wrong = login(anonymous, password="wrong")
    unknown = login(anonymous, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_five_failed_logins_block_the_account_for_a_while(anonymous, operator):
    for _ in range(5):
        assert login(anonymous, password="wrong").status_code == 401
    assert login(anonymous).status_code == 429


@pytest.mark.parametrize(
    "claims, secret",
    [
        ({"exp": 1}, settings.jwt_secret),
        ({}, "another-secret-0123456789-0123456789"),
        ({"iss": "shopsphere-api"}, settings.jwt_secret),
    ],
    ids=["expired", "wrong signature", "from another system"],
)
def test_bad_tokens_are_refused(anonymous, operator, claims, secret):
    token = jwt.encode(
        {"iss": "ams-api", "sub": operator.user_id, "exp": 9999999999, "ver": 0} | claims, secret, "HS256"
    )
    assert anonymous.get("auth/me", headers=bearer(token)).status_code == 401


def test_after_logging_out_every_token_of_the_user_is_refused(anonymous, operator):
    second = bearer(login(anonymous).json()["access_token"])
    assert operator.post("auth/logout").status_code == 204
    assert operator.get("auth/me").status_code == 401
    assert anonymous.get("auth/me", headers=second).status_code == 401
    assert anonymous.get("auth/me", headers=bearer(login(anonymous).json()["access_token"])).status_code == 200


def test_admin_creates_users(admin, anonymous):
    data = {"email": "New@Example.com", "name": "New", "password": PASSWORD, "role": "VIEWER"}
    assert admin.post("users", json=data).json()["email"] == "new@example.com"
    assert admin.post("users", json=data).status_code == 409
    assert login(anonymous, "new@example.com").status_code == 200
    assert admin.get("users").json()["total"] == 2


def test_a_blocked_user_is_locked_out_at_once(admin, operator):
    assert operator.get("incidents").status_code == 200
    assert admin.patch(f"users/{operator.user_id}", json={"active": False}).json()["active"] is False
    assert operator.get("incidents").status_code == 401


def test_admins_cannot_change_themselves(admin):
    assert admin.patch(f"users/{admin.user_id}", json={"role": "VIEWER"}).status_code == 409


@pytest.mark.parametrize("path", ["auth/me", "users", "services", "incidents", "notifications", "audit-logs"])
def test_everything_needs_a_login(anonymous, path):
    assert anonymous.get(path).status_code == 401


def test_roles_limit_what_a_user_may_do(viewer, operator, service_id):
    incident = {"title": "x", "severity": "INFO", "service_id": service_id}
    assert viewer.get("incidents").status_code == 200
    assert viewer.post("incidents", json=incident).status_code == 403
    assert operator.post("incidents", json=incident).status_code == 201
    assert operator.post("services", json={"name": "x"}).status_code == 403
    assert operator.get("users").status_code == 403
    assert operator.get("audit-logs").status_code == 403
