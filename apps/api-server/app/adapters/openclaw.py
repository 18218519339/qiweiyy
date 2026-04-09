from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime
from typing import Any

import httpx

from app.adapters.interfaces import AuditStorage, IMGateway
from app.contracts import BotAction, InboundMessage, MemberEvent


class OpenClawSignatureVerifier:
    def __init__(self, shared_secret: str) -> None:
        self.shared_secret = shared_secret

    def sign(self, payload: dict[str, Any]) -> str:
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return hmac.new(self.shared_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

    def verify(self, payload: dict[str, Any], signature: str | None) -> bool:
        if not self.shared_secret or not signature:
            return False
        expected = self.sign(payload)
        return hmac.compare_digest(expected, signature)


class OpenClawIngressAdapter:
    def __init__(self, shared_secret: str) -> None:
        self.verifier = OpenClawSignatureVerifier(shared_secret)

    def verify_signature(self, payload: dict[str, Any], signature: str | None) -> bool:
        return self.verifier.verify(payload, signature)

    def map_message_event(self, payload: dict[str, Any]) -> InboundMessage:
        conversation = payload.get("conversation") or {}
        sender = payload.get("sender") or {}
        message = payload.get("message") or {}
        occurred_at = _parse_datetime(payload.get("occurred_at"))
        text = str(message.get("text") or payload.get("text") or "")
        return InboundMessage(
            source="openclaw_live",
            source_message_id=str(message.get("id") or payload["event_id"]),
            sender_id=str(sender.get("id") or "unknown_sender"),
            sender_name=str(sender.get("name") or "未知发送方"),
            chat_id=str(conversation.get("id") or "unknown_conversation"),
            chat_type=str(conversation.get("type") or "customer_group"),
            content=text,
            sent_at=occurred_at,
            raw_payload=payload,
        )

    def map_member_event(self, payload: dict[str, Any]) -> MemberEvent:
        conversation = payload.get("conversation") or {}
        member = payload.get("member") or {}
        occurred_at = _parse_datetime(payload.get("occurred_at"))
        return MemberEvent(
            source="openclaw_live",
            source_event_id=str(payload["event_id"]),
            event_type="member_joined",
            group_id=str(conversation.get("id") or payload.get("group_id") or "unknown_group"),
            member_id=str(member.get("id") or "unknown_member"),
            member_name=str(member.get("name") or "未知成员"),
            occurred_at=occurred_at,
            raw_payload=payload,
        )


class OpenClawLiveGateway(IMGateway):
    def __init__(
        self,
        base_url: str,
        shared_secret: str,
        outbound_enabled: bool,
        request_timeout_seconds: float,
        audit_storage: AuditStorage,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.shared_secret = shared_secret
        self.outbound_enabled = outbound_enabled
        self.request_timeout_seconds = request_timeout_seconds
        self.audit_storage = audit_storage

    def send_reply(self, message: InboundMessage, action: BotAction) -> None:
        if not action.reply_text:
            return
        conversation_id = self._resolve_conversation_id(message, action)
        payload = {
            "conversation_id": conversation_id,
            "message_id": message.source_message_id,
            "reply_text": action.reply_text,
        }
        self._post("openclaw_outbound_reply_sent", "openclaw_outbound_reply_failed", "/outbound/reply", payload)

    def send_broadcast(self, action: BotAction) -> dict[str, Any] | None:
        target_group_id = action.target_group_id or ""
        payload = {
            "group_id": target_group_id,
            "markdown": action.broadcast_template or action.reply_text or "",
            "target_member_id": action.target_member_id,
        }
        self._post(
            "openclaw_outbound_broadcast_sent",
            "openclaw_outbound_broadcast_failed",
            "/outbound/broadcast",
            payload,
        )
        return {"status": "sent"}

    def send_customer_welcome(self, action: BotAction) -> dict[str, Any] | None:
        payload = {
            "staff_user_id": action.target_staff_user_id,
            "target_member_id": action.target_member_id,
            "landing_page_url": action.landing_page_url,
            "message": action.reply_text or "",
        }
        self._post(
            "openclaw_outbound_customer_welcome_sent",
            "openclaw_outbound_customer_welcome_failed",
            "/outbound/customer-welcome",
            payload,
        )
        return {"status": "sent"}

    def notify_internal(self, users: list[str], action: BotAction) -> None:
        if not users:
            return
        payload = {
            "users": users,
            "message": action.reply_text or action.broadcast_template or "",
        }
        self._post(
            "openclaw_outbound_internal_sent",
            "openclaw_outbound_internal_failed",
            "/outbound/internal-notify",
            payload,
        )

    def validate_webhook(self, payload: dict) -> bool:
        return "source_message_id" in payload and "content" in payload

    def _resolve_conversation_id(self, message: InboundMessage, action: BotAction) -> str:
        if action.target_group_id:
            return action.target_group_id
        raw_payload = message.raw_payload or {}
        conversation = raw_payload.get("conversation") or {}
        return str(conversation.get("id") or message.chat_id)

    def _post(self, success_event: str, failure_event: str, path: str, payload: dict[str, Any]) -> None:
        if not self.outbound_enabled:
            self.audit_storage.append(
                f"{failure_event}_skipped",
                {"reason": "outbound_disabled", **payload},
            )
            return
        url = f"{self.base_url}{path}"
        headers = {"X-OpenClaw-Secret": self.shared_secret}
        try:
            response = httpx.post(url, json=payload, headers=headers, timeout=self.request_timeout_seconds)
            response.raise_for_status()
            self.audit_storage.append(success_event, payload)
        except Exception as exc:  # pragma: no cover - exercised via tests
            self.audit_storage.append(failure_event, {**payload, "error": str(exc), "url": url})


def _parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    raise ValueError("invalid datetime value")
