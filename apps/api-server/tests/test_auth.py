from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from conftest import login_admin


def test_login_sets_session_cookie_and_me_returns_admin_identity() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "password123"},
    )
    me_response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert "set-cookie" in response.headers
    assert me_response.status_code == 200
    assert me_response.json() == {"username": "admin"}


def test_login_rejects_invalid_credentials() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong"},
    )

    assert response.status_code == 401


def test_protected_api_requires_login_but_public_endpoints_stay_accessible() -> None:
    app = create_app()
    client = TestClient(app)

    protected_response = client.get("/api/v1/events")
    health_response = client.get("/api/v1/health")
    callback_response = client.get("/api/v1/integrations/wecom/callback")

    assert protected_response.status_code == 401
    assert health_response.status_code == 200
    assert callback_response.status_code != 401


def test_logout_clears_session_and_blocks_future_access() -> None:
    app = create_app()
    client = TestClient(app)
    login_admin(client)

    protected_before = client.get("/api/v1/events")
    logout_response = client.post("/api/v1/auth/logout")
    protected_after = client.get("/api/v1/events")

    assert protected_before.status_code == 200
    assert logout_response.status_code == 200
    assert protected_after.status_code == 401


def test_console_requires_login_and_renders_console_after_login() -> None:
    app = create_app()
    client = TestClient(app)

    unauthenticated = client.get("/console")
    login_admin(client)
    authenticated = client.get("/console")

    assert unauthenticated.status_code == 200
    assert "login-form" in unauthenticated.text
    assert "/api/v1/bot-ops/overview" not in unauthenticated.text
    assert authenticated.status_code == 200
    assert "Project Foundation Console" in authenticated.text
