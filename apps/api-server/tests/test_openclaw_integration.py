from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone

import httpx
from fastapi.testclient import TestClient

from app.adapters.mock import NullAuditStorage
from app.contracts import BotAction, InboundMessage
from app.main import create_app
from conftest import login_admin


def _sign(secret: str, payload: dict) -> str:
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_openclaw_message_event_is_mapped_to_existing_message_pipeline(monkeypatch) -> None:
    monkeypatch.setenv("IM_GATEWAY_MODE", "openclaw_live")
    monkeypatch.setenv("OPENCLAW_ENABLED", "true")
    monkeypatch.setenv("OPENCLAW_SHARED_SECRET", "unit-test-secret")
    monkeypatch.setenv("OPENCLAW_BASE_URL", "https://openclaw.example.com")
    monkeypatch.setenv("OPENCLAW_OUTBOUND_ENABLED", "false")

    app = create_app()
    client = TestClient(app)
    payload = {
        "event_id": "evt-msg-001",
        "event_type": "message.received",
        "occurred_at": datetime(2026, 3, 31, 10, 0, tzinfo=timezone.utc).isoformat(),
        "conversation": {
            "id": "conv-001",
            "type": "customer_group",
        },
        "sender": {
            "id": "sender-001",
            "name": "OpenClaw Buyer",
        },
        "message": {
            "id": "oc-msg-001",
            "text": "Need quote for server CPU 8380 qty 200 urgent",
        },
        "raw_payload": {"channel": "openclaw"},
    }

    response = client.post(
        "/api/v1/integrations/openclaw/events",
        json=payload,
        headers={"X-OpenClaw-Signature": _sign("unit-test-secret", payload)},
    )

    assert response.status_code == 202
    body = response.json()
    assert body["lead"]["lead_id"] == "CPU-260331-001-A"
    assert body["lead"]["category_code"] == "CPU"
    assert body["bot_action"]["create_lead"] is True


def test_openclaw_member_join_event_is_mapped_to_existing_member_pipeline(monkeypatch) -> None:
    monkeypatch.setenv("IM_GATEWAY_MODE", "openclaw_live")
    monkeypatch.setenv("OPENCLAW_ENABLED", "true")
    monkeypatch.setenv("OPENCLAW_SHARED_SECRET", "unit-test-secret")
    monkeypatch.setenv("OPENCLAW_BASE_URL", "https://openclaw.example.com")
    monkeypatch.setenv("OPENCLAW_OUTBOUND_ENABLED", "false")

    app = create_app()
    client = TestClient(app)
    payload = {
        "event_id": "evt-member-001",
        "event_type": "member.joined",
        "occurred_at": datetime(2026, 3, 31, 10, 0, tzinfo=timezone.utc).isoformat(),
        "conversation": {
            "id": "group-cpu-east",
            "type": "customer_group",
        },
        "member": {
            "id": "member-001",
            "name": "OpenClaw Supplier",
        },
        "raw_payload": {"channel": "openclaw"},
    }

    response = client.post(
        "/api/v1/integrations/openclaw/events",
        json=payload,
        headers={"X-OpenClaw-Signature": _sign("unit-test-secret", payload)},
    )

    assert response.status_code == 202
    assert response.json()["scheduled_tasks"] == 1
    assert response.json()["member_id"] == "member-001"


def test_openclaw_event_rejects_invalid_signature(monkeypatch) -> None:
    monkeypatch.setenv("IM_GATEWAY_MODE", "openclaw_live")
    monkeypatch.setenv("OPENCLAW_ENABLED", "true")
    monkeypatch.setenv("OPENCLAW_SHARED_SECRET", "unit-test-secret")
    monkeypatch.setenv("OPENCLAW_BASE_URL", "https://openclaw.example.com")
    monkeypatch.setenv("OPENCLAW_OUTBOUND_ENABLED", "false")

    app = create_app()
    client = TestClient(app)
    payload = {
        "event_id": "evt-msg-001",
        "event_type": "message.received",
        "occurred_at": datetime(2026, 3, 31, 10, 0, tzinfo=timezone.utc).isoformat(),
        "conversation": {"id": "conv-001", "type": "customer_group"},
        "sender": {"id": "sender-001", "name": "OpenClaw Buyer"},
        "message": {"id": "oc-msg-001", "text": "如何报价"},
    }

    response = client.post(
        "/api/v1/integrations/openclaw/events",
        json=payload,
        headers={"X-OpenClaw-Signature": "bad-signature"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "invalid openclaw signature"


def test_openclaw_live_gateway_send_reply_posts_expected_payload(monkeypatch) -> None:
    from app.adapters.openclaw import OpenClawLiveGateway

    captured: dict[str, object] = {}

    def fake_post(url: str, *, json: dict, headers: dict, timeout: float) -> object:
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        captured["timeout"] = timeout
        return httpx.Response(status_code=202, request=httpx.Request("POST", url))

    monkeypatch.setattr("app.adapters.openclaw.httpx.post", fake_post)
    audit = NullAuditStorage()
    gateway = OpenClawLiveGateway(
        base_url="https://openclaw.example.com",
        shared_secret="unit-test-secret",
        outbound_enabled=True,
        request_timeout_seconds=6.0,
        audit_storage=audit,
    )
    message = InboundMessage(
        source="openclaw",
        source_message_id="oc-msg-001",
        sender_id="sender-001",
        sender_name="Buyer",
        chat_id="conv-001",
        chat_type="customer_group",
        content="如何报价",
        sent_at=datetime(2026, 3, 31, 10, 0, tzinfo=timezone.utc),
        raw_payload={"openclaw": {"conversation_id": "conv-001"}},
    )
    action = BotAction(reply_text="报价流程：请先确认型号、数量、交期。")

    gateway.send_reply(message, action)

    assert captured["url"] == "https://openclaw.example.com/outbound/reply"
    assert captured["json"] == {
        "conversation_id": "conv-001",
        "message_id": "oc-msg-001",
        "reply_text": "报价流程：请先确认型号、数量、交期。",
    }
    assert captured["headers"] == {"X-OpenClaw-Secret": "unit-test-secret"}
    assert captured["timeout"] == 6.0
    assert audit.events[-1]["event_type"] == "openclaw_outbound_reply_sent"


def test_openclaw_live_gateway_send_broadcast_failure_is_audited(monkeypatch) -> None:
    from app.adapters.openclaw import OpenClawLiveGateway

    def fake_post(url: str, *, json: dict, headers: dict, timeout: float) -> object:
        raise httpx.ConnectError("network down", request=httpx.Request("POST", url))

    monkeypatch.setattr("app.adapters.openclaw.httpx.post", fake_post)
    audit = NullAuditStorage()
    gateway = OpenClawLiveGateway(
        base_url="https://openclaw.example.com",
        shared_secret="unit-test-secret",
        outbound_enabled=True,
        request_timeout_seconds=6.0,
        audit_storage=audit,
    )
    action = BotAction(
        broadcast_template="### 需求播报",
        target_group_id="group-cpu-east",
    )

    gateway.send_broadcast(action)

    assert audit.events[-1]["event_type"] == "openclaw_outbound_broadcast_failed"
    assert audit.events[-1]["payload"]["group_id"] == "group-cpu-east"
    assert "network down" in audit.events[-1]["payload"]["error"]


def test_system_config_exposes_gateway_mode(monkeypatch) -> None:
    monkeypatch.setenv("IM_GATEWAY_MODE", "openclaw_live")
    monkeypatch.setenv("OPENCLAW_ENABLED", "true")
    monkeypatch.setenv("OPENCLAW_BASE_URL", "https://openclaw.example.com")

    app = create_app()
    client = TestClient(app)
    login_admin(client)

    response = client.get("/api/v1/system/config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["im_gateway_mode"] == "openclaw_live"
    assert payload["openclaw_enabled"] is True
    assert payload["openclaw_base_url"] == "https://openclaw.example.com"
