from __future__ import annotations

import os

from fastapi.testclient import TestClient


def pytest_configure() -> None:
    os.environ.setdefault("ADMIN_USERNAME", "admin")
    os.environ.setdefault("ADMIN_PASSWORD", "password123")
    os.environ.setdefault("ADMIN_SESSION_SECRET", "test-session-secret")


def login_admin(client: TestClient, username: str = "admin", password: str = "password123") -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
