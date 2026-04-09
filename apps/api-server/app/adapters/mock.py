from __future__ import annotations

from app.adapters.interfaces import AIClassifier, AuditStorage, IMGateway
from app.contracts import BotAction, ClassificationResult, InboundMessage


class MockClassifier(AIClassifier):
    def classify_message(self, message: InboundMessage) -> ClassificationResult:
        content = message.content.strip()
        upper_content = content.upper()

        if any(
            token in content
            for token in [
                "\u5982\u4f55\u62a5\u4ef7",
                "\u5982\u4f55\u5165\u7fa4",
                "\u5982\u4f55\u53d1\u5e03\u9700\u6c42",
            ]
        ) or "FAQ" in upper_content:
            if "\u5165\u7fa4" in content:
                intent = "join_group_help"
            elif "\u53d1\u5e03\u9700\u6c42" in content:
                intent = "publish_demand_help"
            else:
                intent = "pricing_help"
            return ClassificationResult(
                customer_type="UNKNOWN",
                category_code="FAQ",
                urgency_level="C",
                completeness_score=100,
                confidence_score=0.99,
                risk_flags=["faq"],
                structured_specs={"intent": intent},
            )

        if any(token in content for token in ["\u770b\u770b\u884c\u60c5", "\u53c2\u8003\u4e00\u4e0b"]):
            return ClassificationResult(
                customer_type="UNKNOWN",
                category_code="UNKNOWN",
                urgency_level="C",
                completeness_score=20,
                confidence_score=0.35,
                risk_flags=["needs_manual_review"],
                structured_specs={},
            )

        category = "MEM"
        model = "unknown"
        region = "\u534e\u4e1c"
        if "GPU" in upper_content or "A100" in upper_content:
            category = "GPU"
            model = "A100"
            region = "\u534e\u5317"
        elif "CPU" in upper_content or "8380" in upper_content or "8452" in upper_content:
            category = "CPU"
            model = "8380" if "8380" in upper_content else "8452" if "8452" in upper_content else "unknown"
            region = "\u534e\u4e1c"
        elif any(token in content for token in ["\u6574\u673a", "\u670d\u52a1\u5668"]):
            category = "SVR"
            model = "server"
            region = "\u534e\u5357"

        urgency = (
            "A"
            if any(
                token in content
                for token in [
                    "\u6025",
                    "\u73b0\u8d27",
                    "\u4eca\u5929",
                    "\u9a6c\u4e0a",
                    "\u62a5\u4ef7",
                    "urgent",
                    "URGENT",
                ]
            )
            else "B"
        )
        completeness = 92 if any(token in upper_content for token in ["8380", "8452", "A100", "DDR5"]) else 76

        return ClassificationResult(
            customer_type="B",
            category_code=category,
            urgency_level=urgency,
            completeness_score=completeness,
            confidence_score=0.92,
            risk_flags=["high_intent"] if any(token in content for token in ["\u62a5\u4ef7", "\u6c42\u8d2d"]) else [],
            structured_specs={
                "model": model,
                "region": region,
                "quantity": 200 if "200" in content else 50,
                "delivery_region": region,
            },
        )


class WebhookIMGateway(IMGateway):
    def __init__(self) -> None:
        self.replies: list[dict] = []
        self.broadcasts: list[dict] = []
        self.notifications: list[dict] = []

    def send_reply(self, message: InboundMessage, action: BotAction) -> None:
        self.replies.append({"message_id": message.source_message_id, "action": action.model_dump()})

    def send_broadcast(self, action: BotAction) -> dict | None:
        self.broadcasts.append(action.model_dump())
        return {"status": "sent"}

    def send_customer_welcome(self, action: BotAction) -> dict | None:
        self.replies.append({"customer_welcome": action.model_dump()})
        return {"status": "sent"}

    def notify_internal(self, users: list[str], action: BotAction) -> None:
        self.notifications.append({"users": users, "action": action.model_dump()})

    def validate_webhook(self, payload: dict) -> bool:
        return "source_message_id" in payload and "content" in payload


class NullAuditStorage(AuditStorage):
    def __init__(self) -> None:
        self.events: list[dict] = []

    def append(self, event_type: str, payload: dict) -> None:
        self.events.append({"event_type": event_type, "payload": payload})
