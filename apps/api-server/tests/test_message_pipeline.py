from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app


def build_message(content: str = "Need quote server CPU 8380 qty 200 urgent", message_id: str = "msg-001") -> dict:
    return {
        "source": "mock-webhook",
        "source_message_id": message_id,
        "sender_id": f"sender-{message_id}",
        "sender_name": "Test Supplier",
        "chat_id": "chat-001",
        "chat_type": "customer_group",
        "content": content,
        "sent_at": datetime(2026, 3, 30, 10, 0, tzinfo=timezone.utc).isoformat(),
        "raw_payload": {"text": content},
    }


def test_ingest_message_creates_scheme_aligned_lead_and_matches() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post("/api/v1/webhooks/messages", json=build_message())

    assert response.status_code == 202
    payload = response.json()
    assert payload["lead"]["status"] == "pending_assignment"
    assert payload["lead"]["category_code"] == "CPU"
    assert payload["lead"]["priority"] == "A"
    assert payload["lead"]["lead_id"] == "CPU-260330-001-A"
    assert payload["lead"]["match_count"] >= 1
    assert payload["matches"][0]["supplier_code"] == "CPU-HD-015-S"
    assert payload["bot_action"]["reply_text"] == "已识别到高意向需求，专员会尽快联系您。"
    assert payload["bot_action"]["create_lead"] is True


def test_low_confidence_message_is_queued_for_manual_review() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("看看行情，最近有货吗"),
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["lead"]["status"] == "manual_review"
    assert payload["lead"]["review_reason"] == "low_confidence"
    assert payload["bot_action"]["reply_text"] == "已收到消息，系统正在转人工复核。"
    assert payload["bot_action"]["escalate"] is True


def test_faq_message_returns_help_without_creating_lead() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("如何报价"),
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["lead"] is None
    assert payload["bot_action"]["create_lead"] is False
    assert "报价流程" in payload["bot_action"]["reply_text"]


def test_lead_admin_endpoints_support_review_status_and_dashboard() -> None:
    app = create_app()
    client = TestClient(app)

    create_response = client.post("/api/v1/webhooks/messages", json=build_message())
    lead_id = create_response.json()["lead"]["lead_id"]

    review_response = client.patch(
        f"/api/v1/leads/{lead_id}/review",
        json={
            "assigned_to": "sales_cpu_009",
            "tags": ["category:CPU", "priority:A", "region:华东"],
            "review_reason": "verified_by_sales",
            "status": "assigned",
        },
    )
    status_response = client.patch(
        f"/api/v1/leads/{lead_id}/status",
        json={"status": "quoting", "assigned_to": "sales_cpu_009"},
    )
    lead_response = client.get("/api/v1/leads")
    event_response = client.get("/api/v1/events")
    match_response = client.get(f"/api/v1/leads/{lead_id}/matches")
    supplier_response = client.get("/api/v1/suppliers")
    dashboard_response = client.get("/api/v1/dashboard/summary")
    rule_response = client.get("/api/v1/rules")
    config_response = client.get("/api/v1/system/config")
    health_response = client.get("/api/v1/health")

    assert review_response.status_code == 200
    assert status_response.status_code == 200
    assert lead_response.status_code == 200
    assert event_response.status_code == 200
    assert match_response.status_code == 200
    assert supplier_response.status_code == 200
    assert dashboard_response.status_code == 200
    assert rule_response.status_code == 200
    assert config_response.status_code == 200
    assert health_response.status_code == 200
    assert lead_response.json()["items"][0]["assigned_to"] == "sales_cpu_009"
    assert lead_response.json()["items"][0]["status"] == "quoting"
    assert match_response.json()["items"][0]["score"] >= 80
    assert supplier_response.json()["items"][0]["supplier_code"] == "CPU-HD-015-S"
    assert dashboard_response.json()["total_leads"] == 1
    assert dashboard_response.json()["quoting"] == 1
    assert rule_response.json()["items"][0]["rule_key"] == "faq_pricing"
    assert config_response.json()["environment"] == "development"
    assert health_response.json()["status"] == "ok"


def test_blacklist_hit_blocks_lead_and_is_visible_in_bot_ops() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("GPU A100 spot stock, add wx:bad001 for deal"),
    )
    blacklist_response = client.get("/api/v1/bot-ops/blacklist")
    overview_response = client.get("/api/v1/bot-ops/overview")
    event_response = client.get("/api/v1/events")

    assert response.status_code == 202
    payload = response.json()
    assert payload["lead"] is None
    assert payload["bot_action"]["create_lead"] is False
    assert payload["bot_action"]["escalate"] is True
    assert payload["bot_action"]["reply_text"] == "消息因命中黑名单规则，已转人工审核。"

    assert blacklist_response.status_code == 200
    assert overview_response.status_code == 200
    assert blacklist_response.json()["items"][0]["status"] == "pending_review"
    assert blacklist_response.json()["items"][0]["rule_code"] == "external_contact"
    assert blacklist_response.json()["items"][0]["reason"] == "检测到外部联系方式"
    assert overview_response.json()["pending_blacklist_hits"] == 1
    assert any(item["event_type"] == "blacklist_hit" for item in event_response.json()["items"])


def test_member_join_event_schedules_golden_hour_welcome_tasks() -> None:
    app = create_app()
    client = TestClient(app)
    occurred_at = datetime(2026, 3, 30, 10, 0, tzinfo=timezone.utc)

    response = client.post(
        "/api/v1/webhooks/member-events",
        json={
            "source": "mock-wecom",
            "source_event_id": "evt-join-001",
            "event_type": "member_joined",
            "group_id": "group-cpu-east",
            "member_id": "member-001",
            "member_name": "New Vendor",
            "occurred_at": occurred_at.isoformat(),
            "raw_payload": {"scene": "invite"},
        },
    )
    tasks_response = client.get("/api/v1/bot-ops/welcome-tasks")
    scheduler_response = client.post(
        "/api/v1/bot-ops/scheduler/run-due",
        json={"run_at": datetime(2026, 3, 30, 10, 31, tzinfo=timezone.utc).isoformat()},
    )
    tasks_after_response = client.get("/api/v1/bot-ops/welcome-tasks")

    assert response.status_code == 202
    assert tasks_response.status_code == 200
    assert scheduler_response.status_code == 200
    assert len(tasks_response.json()["items"]) == 4
    assert tasks_response.json()["items"][0]["message_text"]
    assert "主营品类/规格/区域/联系方式/是否现货" in tasks_response.json()["items"][0]["message_text"]
    assert scheduler_response.json()["triggered_count"] == 3
    statuses = [item["status"] for item in tasks_after_response.json()["items"]]
    assert statuses.count("sent") == 3
    assert statuses.count("pending") == 1


def test_lead_broadcast_generates_markdown_and_records_delivery() -> None:
    app = create_app()
    client = TestClient(app)

    create_response = client.post("/api/v1/webhooks/messages", json=build_message())
    lead_id = create_response.json()["lead"]["lead_id"]

    broadcast_response = client.post(
        "/api/v1/bot-ops/broadcasts",
        json={"lead_id": lead_id, "group_id": "group-cpu-east"},
    )
    list_response = client.get("/api/v1/bot-ops/broadcasts")
    groups_response = client.get("/api/v1/bot-ops/groups")
    overview_response = client.get("/api/v1/bot-ops/overview")

    assert broadcast_response.status_code == 202
    assert list_response.status_code == 200
    task = broadcast_response.json()
    assert task["status"] == "sent"
    assert task["group_id"] == "group-cpu-east"
    assert "CPU-260330-001-A" in task["markdown"]
    assert "### 需求播报" in task["markdown"]
    assert "线索编号" in task["markdown"]
    assert "区域：华东" in task["markdown"]
    assert list_response.json()["items"][0]["status"] == "sent"
    assert groups_response.json()["items"][0]["allow_broadcast"] is True
    assert overview_response.json()["sent_broadcasts"] >= 1


def test_zero_build_console_page_is_served_from_backend() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/console")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "项目基础零构建控制台" in response.text
    assert "线索池" in response.text
    assert "发送 Markdown 播报" in response.text
    assert "/api/v1/bot-ops/overview" in response.text
    assert "/api/v1/leads" in response.text


def test_mock_mvp_flow_populates_react_and_console_data_sources() -> None:
    app = create_app()
    client = TestClient(app)

    faq_response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("\u5982\u4f55\u62a5\u4ef7", message_id="msg-faq-001"),
    )
    lead_response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message(message_id="msg-lead-001"),
    )
    manual_review_response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("\u770b\u770b\u884c\u60c5\uff0c\u6700\u8fd1\u6709\u8d27\u5417", message_id="msg-review-001"),
    )
    blacklist_response = client.post(
        "/api/v1/webhooks/messages",
        json=build_message("GPU A100 spot stock, add wx:bad001 for deal", message_id="msg-blacklist-001"),
    )
    member_response = client.post(
        "/api/v1/webhooks/member-events",
        json={
            "source": "mock-wecom",
            "source_event_id": "evt-join-002",
            "event_type": "member_joined",
            "group_id": "group-cpu-east",
            "member_id": "member-002",
            "member_name": "Mock Vendor",
            "occurred_at": datetime(2026, 3, 30, 10, 0, tzinfo=timezone.utc).isoformat(),
            "raw_payload": {"scene": "invite"},
        },
    )
    lead_id = lead_response.json()["lead"]["lead_id"]
    broadcast_response = client.post(
        "/api/v1/bot-ops/broadcasts",
        json={"lead_id": lead_id, "group_id": "group-cpu-east"},
    )
    scheduler_response = client.post(
        "/api/v1/bot-ops/scheduler/run-due",
        json={"run_at": datetime(2026, 3, 30, 10, 31, tzinfo=timezone.utc).isoformat()},
    )

    leads_response = client.get("/api/v1/leads")
    events_response = client.get("/api/v1/events")
    blacklist_hits_response = client.get("/api/v1/bot-ops/blacklist")
    welcome_tasks_response = client.get("/api/v1/bot-ops/welcome-tasks")
    broadcasts_response = client.get("/api/v1/bot-ops/broadcasts")
    system_config_response = client.get("/api/v1/system/config")

    assert faq_response.status_code == 202
    assert faq_response.json()["lead"] is None
    assert lead_response.status_code == 202
    assert lead_response.json()["lead"]["status"] == "pending_assignment"
    assert manual_review_response.status_code == 202
    assert manual_review_response.json()["lead"]["status"] == "manual_review"
    assert blacklist_response.status_code == 202
    assert blacklist_response.json()["lead"] is None
    assert member_response.status_code == 202
    assert member_response.json()["scheduled_tasks"] == 4
    assert broadcast_response.status_code == 202
    assert scheduler_response.status_code == 200
    assert scheduler_response.json()["triggered_count"] >= 3

    assert leads_response.status_code == 200
    lead_statuses = {item["status"] for item in leads_response.json()["items"]}
    assert "pending_assignment" in lead_statuses
    assert "manual_review" in lead_statuses

    assert blacklist_hits_response.status_code == 200
    assert len(blacklist_hits_response.json()["items"]) == 1

    assert welcome_tasks_response.status_code == 200
    welcome_statuses = [item["status"] for item in welcome_tasks_response.json()["items"]]
    assert welcome_statuses.count("sent") >= 3
    assert welcome_statuses.count("pending") == 1

    assert broadcasts_response.status_code == 200
    assert any(item["lead_id"] == lead_id for item in broadcasts_response.json()["items"])

    assert system_config_response.status_code == 200
    system_config = system_config_response.json()
    assert system_config["im_gateway_mode"] == "mock"
    assert system_config["openclaw_enabled"] is False
    assert system_config["use_mock_adapters"] is True

    assert events_response.status_code == 200
    event_types = {item["event_type"] for item in events_response.json()["items"]}
    assert {
        "faq_replied",
        "lead_created",
        "manual_review_queued",
        "blacklist_hit",
        "member_joined",
        "broadcast_created",
        "broadcast_sent",
        "welcome_task_sent",
        "scheduler_run",
    }.issubset(event_types)
