from __future__ import annotations

import base64
import hashlib
import os
import struct
from datetime import datetime, timezone
from urllib.request import ProxyHandler
from xml.etree import ElementTree as ET

from Crypto.Cipher import AES
from fastapi.testclient import TestClient

from app.adapters.wecom import WecomApiClient
from app.main import create_app


TOKEN = "unit-test-token"
CORP_ID = "wx-test-corp"
AES_KEY = base64.b64encode(b"0123456789abcdef0123456789abcdef").decode("utf-8")[:-1]


def _pkcs7_pad(data: bytes) -> bytes:
    block_size = 32
    pad_length = block_size - (len(data) % block_size)
    return data + bytes([pad_length]) * pad_length


def _encrypt_plaintext(xml_text: str, receive_id: str = CORP_ID) -> str:
    aes_key = base64.b64decode(f"{AES_KEY}=")
    iv = aes_key[:16]
    random_prefix = b"0123456789ABCDEF"
    xml_bytes = xml_text.encode("utf-8")
    payload = random_prefix + struct.pack(">I", len(xml_bytes)) + xml_bytes + receive_id.encode("utf-8")
    cipher = AES.new(aes_key, AES.MODE_CBC, iv)
    encrypted = cipher.encrypt(_pkcs7_pad(payload))
    return base64.b64encode(encrypted).decode("utf-8")


def _signature(token: str, timestamp: str, nonce: str, encrypted: str) -> str:
    raw = "".join(sorted([token, timestamp, nonce, encrypted]))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _configure_wecom(monkeypatch) -> None:
    monkeypatch.setenv("IM_GATEWAY_MODE", "wecom_direct")
    monkeypatch.setenv("WECOM_ENABLED", "true")
    monkeypatch.setenv("WECOM_CORP_ID", CORP_ID)
    monkeypatch.setenv("WECOM_AGENT_ID", "1000002")
    monkeypatch.setenv("WECOM_SECRET", "secret")
    monkeypatch.setenv("WECOM_TOKEN", TOKEN)
    monkeypatch.setenv("WECOM_AES_KEY", AES_KEY)


def _member_join_plaintext_xml(
    *,
    create_time: str = "1712560000",
    chat_id: str = "group-cpu-east",
    mem_change_cnt: str = "1",
) -> str:
    return f"""
<xml>
  <ToUserName><![CDATA[{CORP_ID}]]></ToUserName>
  <CreateTime>{create_time}</CreateTime>
  <MsgType><![CDATA[event]]></MsgType>
  <Event><![CDATA[change_external_chat]]></Event>
  <ChangeType><![CDATA[update]]></ChangeType>
  <UpdateDetail><![CDATA[add_member]]></UpdateDetail>
  <ChatId><![CDATA[{chat_id}]]></ChatId>
  <JoinScene>0</JoinScene>
  <MemChangeCnt>{mem_change_cnt}</MemChangeCnt>
</xml>
""".strip()


def _encrypted_callback_xml(encrypted: str) -> str:
    root = ET.Element("xml")
    encrypt_node = ET.SubElement(root, "Encrypt")
    encrypt_node.text = encrypted
    return ET.tostring(root, encoding="unicode")


def test_wecom_callback_get_decrypts_echostr_and_returns_plain_text(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-001"
    encrypted_echo = _encrypt_plaintext("hello-wecom")

    response = client.get(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted_echo),
            "timestamp": timestamp,
            "nonce": nonce,
            "echostr": encrypted_echo,
        },
    )

    assert response.status_code == 200
    assert response.text == "hello-wecom"


def test_wecom_callback_post_member_join_maps_to_existing_member_pipeline(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    app.state.wecom_api_client.get_group_chat = lambda chat_id: {
        "chat_id": chat_id,
        "member_list": [
            {
                "type": 2,
                "unionid": "union-001",
                "name": "External Supplier",
                "group_nickname": "Supplier A",
                "join_time": 1712560000,
            }
        ],
    }
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-002"
    encrypted = _encrypt_plaintext(_member_join_plaintext_xml())

    response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(encrypted),
        headers={"content-type": "application/xml"},
    )
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")
    events = client.get("/api/v1/events")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "processed"
    assert payload["scheduled_tasks"] == 4
    assert payload["member_id"] == "union-001"
    assert len(welcome_tasks.json()["items"]) == 4
    assert any(item["event_type"] == "member_joined" for item in events.json()["items"])


def test_wecom_callback_rejects_invalid_signature(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)

    response = client.get(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": "bad-signature",
            "timestamp": "1712560000",
            "nonce": "nonce-003",
            "echostr": _encrypt_plaintext("hello-wecom"),
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "invalid wecom signature"


def test_wecom_callback_ignores_unsupported_customer_contact_events(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-004"
    plaintext = f"""
<xml>
  <ToUserName><![CDATA[{CORP_ID}]]></ToUserName>
  <CreateTime>1712560001</CreateTime>
  <MsgType><![CDATA[event]]></MsgType>
  <Event><![CDATA[change_external_contact]]></Event>
  <ChangeType><![CDATA[add_external_contact]]></ChangeType>
</xml>
""".strip()
    encrypted = _encrypt_plaintext(plaintext)

    response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(encrypted),
        headers={"content-type": "application/xml"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ignored"


def test_wecom_callback_is_idempotent_for_duplicate_member_events(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    app.state.wecom_api_client.get_group_chat = lambda chat_id: {
        "chat_id": chat_id,
        "member_list": [
            {
                "type": 2,
                "unionid": "union-001",
                "name": "External Supplier",
                "group_nickname": "Supplier A",
                "join_time": 1712560020,
            }
        ],
    }
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-005"
    encrypted = _encrypt_plaintext(_member_join_plaintext_xml(create_time="1712560020"))

    first_response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(encrypted),
        headers={"content-type": "application/xml"},
    )
    second_response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(encrypted),
        headers={"content-type": "application/xml"},
    )
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert second_response.json()["status"] == "duplicate"
    assert len(welcome_tasks.json()["items"]) == 4


def test_wecom_callback_initial_add_member_uses_latest_member_count(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    app.state.wecom_api_client.get_group_chat = lambda chat_id: {
        "chat_id": chat_id,
        "member_list": [
            {
                "type": 2,
                "unionid": "union-old",
                "name": "Old Member",
                "group_nickname": "Old",
                "join_time": 1712559000,
            },
            {
                "type": 2,
                "unionid": "union-new",
                "name": "New Member",
                "group_nickname": "New",
                "join_time": 1712560030,
            },
        ],
    }
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-006"
    encrypted = _encrypt_plaintext(_member_join_plaintext_xml(create_time="1712560030", mem_change_cnt="1"))

    response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, encrypted),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(encrypted),
        headers={"content-type": "application/xml"},
    )
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")

    assert response.status_code == 200
    assert response.json()["status"] == "processed"
    assert response.json()["member_id"] == "union-new"
    assert len(welcome_tasks.json()["items"]) == 4


def test_system_config_exposes_wecom_gateway_mode(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/v1/system/config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["im_gateway_mode"] == "wecom_direct"
    assert payload["wecom_enabled"] is True
    assert payload["wecom_callback_configured"] is True
    assert payload["active_integration"] == "wecom_direct"


def test_wecom_api_client_disables_system_proxy_for_wecom_api_calls(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class DummyOpener:
        def open(self, url, timeout=10):
            captured["url"] = url
            captured["timeout"] = timeout

            class DummyResponse:
                def __enter__(self_inner):
                    return self_inner

                def __exit__(self_inner, exc_type, exc, tb):
                    return None

                def read(self_inner):
                    return b'{"errcode":0,"access_token":"token-001"}'

            return DummyResponse()

    def fake_build_opener(handler):
        captured["handler"] = handler
        return DummyOpener()

    monkeypatch.setattr("app.adapters.wecom.urllib.request.build_opener", fake_build_opener)
    client = WecomApiClient(corp_id="ww-test", secret="secret")

    token = client._get_access_token()

    assert token == "token-001"
    assert isinstance(captured["handler"], ProxyHandler)
    assert captured["handler"].proxies == {}
