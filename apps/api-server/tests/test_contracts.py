from datetime import datetime, timezone

from app.contracts import (
    BotAction,
    ClassificationResult,
    GroupDirectoryEntry,
    InboundMessage,
    LeadRecord,
    WelcomeTask,
)


def test_inbound_message_contract_accepts_required_fields() -> None:
    message = InboundMessage(
        source="mock-webhook",
        source_message_id="msg-001",
        sender_id="sender-001",
        sender_name="tester",
        chat_id="chat-001",
        chat_type="customer_group",
        content="测试消息",
        sent_at=datetime(2026, 3, 30, tzinfo=timezone.utc),
        raw_payload={"text": "测试消息"},
    )

    assert message.chat_type == "customer_group"


def test_classification_result_contract_has_expected_fields() -> None:
    result = ClassificationResult(
        customer_type="B",
        category_code="CPU",
        urgency_level="A",
        completeness_score=88,
        confidence_score=0.92,
        risk_flags=["high_intent"],
        structured_specs={"model": "8380"},
    )

    assert result.category_code == "CPU"


def test_lead_record_and_bot_action_contracts() -> None:
    lead = LeadRecord(
        lead_id="LEAD-001",
        source_message_id="msg-001",
        status="pending_assignment",
        assigned_to=None,
        priority="A",
        category_code="CPU",
        summary="CPU 8380 200颗",
        next_follow_up_at=None,
    )
    action = BotAction(
        reply_text="已收到",
        broadcast_template=None,
        notify_internal_users=["sales_cpu_001"],
        create_lead=True,
        escalate=False,
    )

    assert lead.priority == "A"
    assert action.create_lead is True


def test_welcome_task_contract_supports_customer_welcome_delivery_fields() -> None:
    task = WelcomeTask(
        task_id="welcome-001",
        trigger_type="external_contact",
        staff_user_id="zhangsan",
        external_user_id="external-001",
        external_user_name="tester",
        created_at=datetime(2026, 3, 30, tzinfo=timezone.utc),
        status="sent",
        message_text="hello https://example.com/directory/groups",
        delivery_channel="wecom_customer_welcome",
        landing_page_url="https://example.com/directory/groups",
        welcome_code_present=True,
        last_error=None,
        sent_at=datetime(2026, 3, 30, 1, tzinfo=timezone.utc),
    )

    assert task.trigger_type == "external_contact"
    assert task.status == "sent"
    assert task.delivery_channel == "wecom_customer_welcome"
    assert task.welcome_code_present is True


def test_group_directory_entry_contract_supports_public_qr_configuration() -> None:
    entry = GroupDirectoryEntry(
        entry_id="dir-cpu",
        group_name="B端-CPU 服务器处理器需求群",
        segment="B",
        category_label="CPU",
        qr_code_url="https://cdn.example.com/qr/cpu.png",
        sort_order=10,
        is_enabled=True,
        notes="适合服务器 CPU 询盘",
    )

    assert entry.segment == "B"
    assert entry.qr_code_url.endswith(".png")
