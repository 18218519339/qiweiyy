from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from fastapi import Request
from fastapi.responses import Response


COOKIE_NAME = "project_foundation_admin_session"
DEFAULT_SESSION_TTL_SECONDS = 60 * 60 * 12


def _urlsafe_b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _urlsafe_b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(f"{data}{padding}")


@dataclass(slots=True)
class SessionIdentity:
    username: str
    expires_at: int


class AdminSessionManager:
    def __init__(
        self,
        *,
        username: str,
        password: str,
        session_secret: str,
        ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
    ) -> None:
        self._username = username
        self._password = password
        self._session_secret = session_secret.encode("utf-8")
        self._ttl_seconds = ttl_seconds

    @property
    def username(self) -> str:
        return self._username

    def authenticate(self, username: str, password: str) -> bool:
        return hmac.compare_digest(username, self._username) and hmac.compare_digest(password, self._password)

    def create_session_value(self) -> str:
        payload = {
            "u": self._username,
            "exp": int(time.time()) + self._ttl_seconds,
        }
        payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        signature = hmac.new(self._session_secret, payload_bytes, hashlib.sha256).digest()
        return f"{_urlsafe_b64encode(payload_bytes)}.{_urlsafe_b64encode(signature)}"

    def read_identity(self, request: Request) -> SessionIdentity | None:
        raw_value = request.cookies.get(COOKIE_NAME)
        if not raw_value:
            return None
        parts = raw_value.split(".", 1)
        if len(parts) != 2:
            return None
        payload_part, signature_part = parts
        try:
            payload_bytes = _urlsafe_b64decode(payload_part)
            provided_signature = _urlsafe_b64decode(signature_part)
        except (ValueError, TypeError):
            return None

        expected_signature = hmac.new(self._session_secret, payload_bytes, hashlib.sha256).digest()
        if not hmac.compare_digest(provided_signature, expected_signature):
            return None

        try:
            payload = json.loads(payload_bytes.decode("utf-8"))
            username = payload["u"]
            expires_at = int(payload["exp"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return None

        if username != self._username or expires_at <= int(time.time()):
            return None
        return SessionIdentity(username=username, expires_at=expires_at)

    def set_login_cookie(self, response: Response, *, secure: bool) -> None:
        response.set_cookie(
            key=COOKIE_NAME,
            value=self.create_session_value(),
            httponly=True,
            samesite="lax",
            secure=secure,
            max_age=self._ttl_seconds,
            path="/",
        )

    def clear_login_cookie(self, response: Response, *, secure: bool) -> None:
        response.delete_cookie(
            key=COOKIE_NAME,
            httponly=True,
            samesite="lax",
            secure=secure,
            path="/",
        )
