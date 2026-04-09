from __future__ import annotations

from typing import Any, Protocol

from app.contracts import BotAction, ClassificationResult, InboundMessage


class IMGateway(Protocol):
    def send_reply(self, message: InboundMessage, action: BotAction) -> None: ...

    def send_broadcast(self, action: BotAction) -> dict[str, Any] | None: ...

    def send_customer_welcome(self, action: BotAction) -> dict[str, Any] | None: ...

    def notify_internal(self, users: list[str], action: BotAction) -> None: ...

    def validate_webhook(self, payload: dict) -> bool: ...


class AIClassifier(Protocol):
    def classify_message(self, message: InboundMessage) -> ClassificationResult: ...


class AuditStorage(Protocol):
    def append(self, event_type: str, payload: dict) -> None: ...
