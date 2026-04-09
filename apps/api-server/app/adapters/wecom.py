from __future__ import annotations

import base64
import hmac
import hashlib
import json
import socket
import struct
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any
from xml.etree import ElementTree as ET

from Crypto.Cipher import AES

from app.adapters.interfaces import IMGateway
from app.repositories.memory import MemoryStore
from app.contracts import BotAction, ExternalContactEvent, InboundMessage, MemberEvent


class WecomCallbackAdapter:
    def __init__(self, token: str, aes_key: str, corp_id: str) -> None:
        if not aes_key:
            raise ValueError("wecom aes key is required")
        self.token = token
        self.aes_key = base64.b64decode(f"{aes_key}=")
        self.corp_id = corp_id

    def verify_url(self, *, msg_signature: str, timestamp: str, nonce: str, echostr: str) -> str:
        self._ensure_signature(msg_signature, timestamp, nonce, echostr)
        return self._decrypt(encrypted_b64=echostr)

    def parse_callback(self, *, msg_signature: str, timestamp: str, nonce: str, body: str) -> dict[str, str]:
        root = ET.fromstring(body)
        encrypted = root.findtext("Encrypt")
        if not encrypted:
            raise ValueError("missing Encrypt node")
        self._ensure_signature(msg_signature, timestamp, nonce, encrypted)
        plaintext_xml = self._decrypt(encrypted_b64=encrypted)
        return self._parse_plaintext_xml(plaintext_xml)

    def is_supported_external_contact_event(self, payload: dict[str, str]) -> bool:
        return (
            payload.get("Event") == "change_external_contact"
            and payload.get("ChangeType") == "add_external_contact"
        )

    def is_supported_member_join_event(self, payload: dict[str, str]) -> bool:
        return (
            payload.get("Event") == "change_external_chat"
            and payload.get("ChangeType") == "update"
            and payload.get("UpdateDetail") == "add_member"
        )

    def map_external_contact_event(self, payload: dict[str, str]) -> ExternalContactEvent:
        occurred_at = self._parse_timestamp(payload.get("CreateTime"))
        external_user_id = payload.get("ExternalUserID") or "unknown_external_user"
        return ExternalContactEvent(
            source="wecom_direct",
            source_event_id=self.build_dedupe_key(payload),
            staff_user_id=payload.get("UserID") or "unknown_staff_user",
            external_user_id=external_user_id,
            external_user_name=payload.get("external_user_name") or external_user_id,
            state=payload.get("State") or None,
            welcome_code=payload.get("WelcomeCode") or None,
            occurred_at=occurred_at,
            raw_payload=dict(payload),
        )

    def map_member_event(self, payload: dict[str, str]) -> MemberEvent:
        occurred_at = self._parse_timestamp(payload.get("CreateTime"))
        member_id = payload.get("member_id") or "unknown_member"
        member_name = payload.get("member_name") or member_id
        return MemberEvent(
            source="wecom_direct",
            source_event_id=self.build_dedupe_key(payload),
            event_type="member_joined",
            group_id=payload.get("ChatId") or "unknown_group",
            member_id=member_id,
            member_name=member_name,
            occurred_at=occurred_at,
            raw_payload=dict(payload),
        )

    def build_dedupe_key(self, payload: dict[str, str]) -> str:
        parts = [
            payload.get("Event") or "unknown",
            payload.get("ChangeType") or "unknown",
            payload.get("UpdateDetail") or "unknown",
            payload.get("ChatId") or "unknown_group",
            payload.get("member_id") or payload.get("ExternalUserID") or payload.get("UserID") or "unknown_member",
            payload.get("CreateTime") or payload.get("JoinTime") or "0",
        ]
        return "|".join(parts)

    def describe_event(self, payload: dict[str, str]) -> dict[str, str]:
        return {
            "event": payload.get("Event") or "",
            "change_type": payload.get("ChangeType") or "",
            "update_detail": payload.get("UpdateDetail") or "",
            "chat_id": payload.get("ChatId") or "",
            "external_user_id": payload.get("ExternalUserID") or "",
            "user_id": payload.get("UserID") or "",
            "state": payload.get("State") or "",
        }

    def _ensure_signature(self, msg_signature: str, timestamp: str, nonce: str, encrypted: str) -> None:
        expected = self._signature(timestamp=timestamp, nonce=nonce, encrypted=encrypted)
        if not hmac_compare(expected, msg_signature):
            raise PermissionError("invalid wecom signature")

    def _signature(self, *, timestamp: str, nonce: str, encrypted: str) -> str:
        raw = "".join(sorted([self.token, timestamp, nonce, encrypted]))
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()

    def _decrypt(self, *, encrypted_b64: str) -> str:
        cipher = AES.new(self.aes_key, AES.MODE_CBC, self.aes_key[:16])
        decrypted = cipher.decrypt(base64.b64decode(encrypted_b64))
        unpadded = self._pkcs7_unpad(decrypted)
        xml_length = struct.unpack(">I", unpadded[16:20])[0]
        xml_bytes = unpadded[20 : 20 + xml_length]
        receive_id = unpadded[20 + xml_length :].decode("utf-8")
        if self.corp_id and receive_id != self.corp_id:
            raise ValueError("invalid wecom receive id")
        return xml_bytes.decode("utf-8")

    @staticmethod
    def _pkcs7_unpad(data: bytes) -> bytes:
        pad_length = data[-1]
        if pad_length < 1 or pad_length > 32:
            raise ValueError("invalid padding")
        return data[:-pad_length]

    @staticmethod
    def _parse_plaintext_xml(xml_text: str) -> dict[str, str]:
        root = ET.fromstring(xml_text)
        payload: dict[str, str] = {}
        for child in root:
            payload[child.tag] = child.text or ""
        return payload

    @staticmethod
    def _parse_timestamp(value: str | None) -> datetime:
        if value and value.isdigit():
            return datetime.fromtimestamp(int(value), tz=timezone.utc)
        return datetime.now(timezone.utc)


class WecomDirectGateway(IMGateway):
    def __init__(
        self,
        api_client: "WecomApiClient | None",
        store: MemoryStore,
        customer_welcome_enabled: bool,
        group_mass_enabled: bool,
    ) -> None:
        self.api_client = api_client
        self.store = store
        self.customer_welcome_enabled = customer_welcome_enabled
        self.group_mass_enabled = group_mass_enabled
        self.host = socket.gethostname()

    def send_reply(self, message: InboundMessage, action: BotAction) -> None:
        return None

    def send_broadcast(self, action: BotAction) -> dict[str, Any] | None:
        if not self.group_mass_enabled:
            raise ValueError("wecom group mass is disabled")
        if self.api_client is None:
            raise ValueError("wecom api client is not configured")

        target_group_id = action.target_group_id or ""
        if not target_group_id:
            raise ValueError("missing target group id")

        sender = self.store.wecom_group_owners.get(target_group_id)
        if not sender:
            raise ValueError("missing wecom group owner for target group")

        day_key = f"{target_group_id}:{datetime.now(timezone.utc).date().isoformat()}"
        if day_key in self.store.wecom_group_mass_daily_keys:
            raise ValueError("daily limit reached")

        result = self.api_client.create_group_welcome(
            sender=sender,
            text_content=action.broadcast_template or action.reply_text or "",
        )
        self.store.wecom_group_mass_daily_keys.add(day_key)
        return {"status": "queued_confirmation", "wecom_task_id": str(result.get("msgid") or result.get("msg_id") or "")}

    def send_customer_welcome(self, action: BotAction) -> dict[str, Any] | None:
        if not self.customer_welcome_enabled:
            raise ValueError("wecom customer welcome is disabled")
        if self.api_client is None:
            raise ValueError("wecom api client is not configured")
        if not action.welcome_code:
            raise ValueError("missing welcome_code")

        result = self.api_client.send_customer_welcome(
            welcome_code=action.welcome_code,
            text_content=action.reply_text or "",
        )
        return {"status": "sent", "detail": result}

    def notify_internal(self, users: list[str], action: BotAction) -> None:
        return None

    def validate_webhook(self, payload: dict) -> bool:
        return "Event" in payload or "ChangeType" in payload


class WecomApiClient:
    def __init__(self, corp_id: str, secret: str, agent_id: str = "") -> None:
        self.corp_id = corp_id
        self.secret = secret
        self.agent_id = agent_id
        self._access_token: str | None = None
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def get_group_chat(self, chat_id: str) -> dict[str, Any]:
        access_token = self._get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/groupchat/get?access_token={urllib.parse.quote(access_token)}"
        payload = json.dumps({"chat_id": chat_id, "need_name": 1}).encode("utf-8")
        request = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with self._opener.open(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        if body.get("errcode") not in (0, None):
            raise ValueError(f"wecom groupchat/get failed: {body.get('errmsg') or body.get('errcode')}")
        return body.get("group_chat") or {}

    def create_group_welcome(self, *, sender: str, text_content: str) -> dict[str, Any]:
        access_token = self._get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/add_msg_template?access_token={urllib.parse.quote(access_token)}"
        payload = json.dumps(
            {
                "chat_type": "group",
                "sender": sender,
                "allow_select": True,
                "text": {"content": text_content},
            }
        ).encode("utf-8")
        request = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with self._opener.open(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        if body.get("errcode") not in (0, None):
            raise ValueError(f"wecom add_msg_template failed: {body.get('errmsg') or body.get('errcode')}")
        return body

    def send_customer_welcome(self, *, welcome_code: str, text_content: str) -> dict[str, Any]:
        access_token = self._get_access_token()
        url = f"https://qyapi.weixin.qq.com/cgi-bin/externalcontact/send_welcome_msg?access_token={urllib.parse.quote(access_token)}"
        payload = json.dumps({"welcome_code": welcome_code, "text": {"content": text_content}}).encode("utf-8")
        request = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with self._opener.open(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        if body.get("errcode") not in (0, None):
            raise ValueError(f"wecom send_welcome_msg failed: {body.get('errmsg') or body.get('errcode')}")
        return body

    def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        url = (
            "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
            f"?corpid={urllib.parse.quote(self.corp_id)}&corpsecret={urllib.parse.quote(self.secret)}"
        )
        with self._opener.open(url, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        if body.get("errcode") not in (0, None):
            raise ValueError(f"wecom gettoken failed: {body.get('errmsg') or body.get('errcode')}")
        self._access_token = str(body["access_token"])
        return self._access_token


def hmac_compare(expected: str, actual: str | None) -> bool:
    if not actual:
        return False
    return hmac.compare_digest(expected, actual)
