from __future__ import annotations

import base64
import hashlib
import struct
from urllib.request import ProxyHandler
from xml.etree import ElementTree as ET

from Crypto.Cipher import AES
from fastapi.testclient import TestClient

from app.adapters.wecom import WecomApiClient
from app.main import create_app
from conftest import login_admin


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
    monkeypatch.setenv("WECOM_CUSTOMER_WELCOME_ENABLED", "true")
    monkeypatch.setenv("WECOM_GROUP_MASS_ENABLED", "true")
    monkeypatch.setenv("WECOM_CORP_ID", CORP_ID)
    monkeypatch.setenv("WECOM_AGENT_ID", "1000002")
    monkeypatch.setenv("WECOM_SECRET", "secret")
    monkeypatch.setenv("WECOM_TOKEN", TOKEN)
    monkeypatch.setenv("WECOM_AES_KEY", AES_KEY)


def _external_contact_plaintext_xml(
    *,
    create_time: str = "1712560000",
    staff_user_id: str = "zhangsan",
    external_user_id: str = "wm-test-external-001",
    state: str = "qr_cpu",
    welcome_code: str | None = "welcome-code-001",
) -> str:
    welcome_code_node = f"<WelcomeCode><![CDATA[{welcome_code}]]></WelcomeCode>" if welcome_code is not None else ""
    return f"""
<xml>
  <ToUserName><![CDATA[{CORP_ID}]]></ToUserName>
  <CreateTime>{create_time}</CreateTime>
  <MsgType><![CDATA[event]]></MsgType>
  <Event><![CDATA[change_external_contact]]></Event>
  <ChangeType><![CDATA[add_external_contact]]></ChangeType>
  <UserID><![CDATA[{staff_user_id}]]></UserID>
  <ExternalUserID><![CDATA[{external_user_id}]]></ExternalUserID>
  <State><![CDATA[{state}]]></State>
  {welcome_code_node}
</xml>
""".strip()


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


def test_wecom_callback_processes_add_external_contact_and_sends_customer_welcome(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    captured: dict[str, str] = {}
    app.state.wecom_api_client.send_customer_welcome = lambda **kwargs: captured.update(kwargs) or {"errcode": 0}
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-002"
    encrypted = _encrypt_plaintext(_external_contact_plaintext_xml())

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
    login_admin(client)
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")
    events = client.get("/api/v1/events")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "processed"
    assert payload["welcome_status"] == "sent"
    assert payload["external_user_id"] == "wm-test-external-001"
    assert captured["welcome_code"] == "welcome-code-001"
    assert "/directory/groups" in captured["text_content"]
    assert "点击群名称查看对应二维码" in captured["text_content"]
    task = welcome_tasks.json()["items"][0]
    assert task["trigger_type"] == "external_contact"
    assert task["staff_user_id"] == "zhangsan"
    assert task["external_user_id"] == "wm-test-external-001"
    assert task["delivery_channel"] == "wecom_customer_welcome"
    assert task["landing_page_url"].endswith("/directory/groups")
    assert task["status"] == "sent"
    assert task["welcome_code_present"] is True
    assert task["sent_at"] is not None
    assert any(item["event_type"] == "external_contact_added" for item in events.json()["items"])
    assert any(item["event_type"] == "customer_welcome_sent" for item in events.json()["items"])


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


def test_wecom_callback_is_idempotent_for_duplicate_external_contact_events(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    app.state.wecom_api_client.send_customer_welcome = lambda **kwargs: {"errcode": 0}
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-004"
    encrypted = _encrypt_plaintext(_external_contact_plaintext_xml(create_time="1712560020"))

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
    login_admin(client)
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert second_response.json()["status"] == "duplicate"
    assert len(welcome_tasks.json()["items"]) == 1


def test_wecom_callback_readded_customer_creates_second_welcome_task(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    call_count = {"count": 0}

    def _send_customer_welcome(**kwargs):
        call_count["count"] += 1
        return {"errcode": 0}

    app.state.wecom_api_client.send_customer_welcome = _send_customer_welcome
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-005"
    first = _encrypt_plaintext(_external_contact_plaintext_xml(create_time="1712560100", welcome_code="welcome-code-101"))
    second = _encrypt_plaintext(_external_contact_plaintext_xml(create_time="1712560200", welcome_code="welcome-code-201"))

    first_response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, first),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(first),
        headers={"content-type": "application/xml"},
    )
    second_response = client.post(
        "/api/v1/integrations/wecom/callback",
        params={
            "msg_signature": _signature(TOKEN, timestamp, nonce, second),
            "timestamp": timestamp,
            "nonce": nonce,
        },
        content=_encrypted_callback_xml(second),
        headers={"content-type": "application/xml"},
    )
    login_admin(client)
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert second_response.json()["status"] == "processed"
    assert call_count["count"] == 2
    assert len(welcome_tasks.json()["items"]) == 2
    assert all(item["status"] == "sent" for item in welcome_tasks.json()["items"])


def test_wecom_callback_marks_task_failed_when_welcome_code_missing(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    app.state.wecom_api_client.send_customer_welcome = lambda **kwargs: {"errcode": 0}
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-006"
    encrypted = _encrypt_plaintext(_external_contact_plaintext_xml(welcome_code=None))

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
    login_admin(client)
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")
    events = client.get("/api/v1/events")

    assert response.status_code == 200
    assert response.json()["welcome_status"] == "failed"
    task = welcome_tasks.json()["items"][0]
    assert task["status"] == "failed"
    assert task["welcome_code_present"] is False
    assert "welcome_code" in task["last_error"]
    assert any(item["event_type"] == "customer_welcome_failed" for item in events.json()["items"])


def test_wecom_callback_ignores_group_join_events_after_group_welcome_is_disabled(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)
    timestamp = "1712560000"
    nonce = "nonce-007"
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
    login_admin(client)
    welcome_tasks = client.get("/api/v1/bot-ops/welcome-tasks")
    events = client.get("/api/v1/events")

    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
    assert response.json()["reason"] == "group_welcome_disabled"
    assert welcome_tasks.json()["items"] == []
    assert any(item["event_type"] == "ignored_group_welcome_disabled" for item in events.json()["items"])


def test_system_config_exposes_wecom_customer_welcome_mode(monkeypatch) -> None:
    _configure_wecom(monkeypatch)
    app = create_app()
    client = TestClient(app)
    login_admin(client)

    response = client.get("/api/v1/system/config")

    assert response.status_code == 200
    payload = response.json()
    assert payload["im_gateway_mode"] == "wecom_direct"
    assert payload["wecom_enabled"] is True
    assert payload["wecom_callback_configured"] is True
    assert payload["wecom_customer_welcome_enabled"] is True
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
