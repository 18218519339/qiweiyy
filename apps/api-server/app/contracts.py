from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


ChatType = Literal["customer_group", "direct_message", "internal_group"]
WelcomeTaskStatus = Literal["pending", "sent", "failed", "ignored"]
BroadcastStatus = Literal["draft", "queued", "sent", "blocked"]
BlacklistStatus = Literal["pending_review", "confirmed", "dismissed"]
MemberEventType = Literal["member_joined"]
WelcomeTriggerType = Literal["external_contact"]
LeadStatus = Literal[
    "pending_assignment",
    "manual_review",
    "assigned",
    "contacted",
    "spec_confirmed",
    "quoting",
    "negotiating",
    "closed_won",
    "closed_lost",
]
UrgencyLevel = Literal["A", "B", "C"]
CustomerType = Literal["B", "C", "UNKNOWN"]
CategoryCode = Literal["CPU", "GPU", "MEM", "SVR", "ACC", "CHP", "UNKNOWN", "FAQ"]
CreditLevel = Literal["S", "A", "B", "C", "D"]
GroupDirectorySegment = Literal["B", "C"]


class InboundMessage(BaseModel):
    source: str
    source_message_id: str
    sender_id: str
    sender_name: str
    chat_id: str
    chat_type: ChatType
    content: str
    sent_at: datetime
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class MemberEvent(BaseModel):
    source: str
    source_event_id: str
    event_type: MemberEventType
    group_id: str
    member_id: str
    member_name: str
    occurred_at: datetime
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class ExternalContactEvent(BaseModel):
    source: str
    source_event_id: str
    staff_user_id: str
    external_user_id: str
    external_user_name: str
    state: str | None = None
    welcome_code: str | None = None
    occurred_at: datetime
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class ClassificationResult(BaseModel):
    customer_type: CustomerType
    category_code: CategoryCode
    urgency_level: UrgencyLevel
    completeness_score: int
    confidence_score: float
    risk_flags: list[str] = Field(default_factory=list)
    structured_specs: dict[str, Any] = Field(default_factory=dict)


class LeadMatch(BaseModel):
    supplier_id: str
    supplier_code: str
    supplier_name: str
    score: int
    score_label: Literal["high", "medium", "backup"]
    credit_level: CreditLevel
    region: str
    response_eta_hours: int
    reasons: list[str] = Field(default_factory=list)


class LeadRecord(BaseModel):
    lead_id: str
    source_message_id: str
    status: LeadStatus
    assigned_to: str | None
    priority: UrgencyLevel
    category_code: CategoryCode
    customer_type: CustomerType = "UNKNOWN"
    summary: str
    structured_specs: dict[str, Any] = Field(default_factory=dict)
    completeness_score: int = 0
    confidence_score: float = 0
    tags: list[str] = Field(default_factory=list)
    review_reason: str | None = None
    next_follow_up_at: datetime | None = None
    match_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SupplierProfile(BaseModel):
    supplier_id: str
    supplier_code: str
    supplier_name: str
    category_codes: list[CategoryCode]
    regions: list[str]
    credit_level: CreditLevel
    supply_modes: list[str] = Field(default_factory=list)
    response_eta_hours: int = 24
    inventory_status: str = "spot"
    tags: list[str] = Field(default_factory=list)


class GroupProfile(BaseModel):
    group_id: str
    group_name: str
    category_codes: list[CategoryCode]
    allow_broadcast: bool = True
    qa_only: bool = False
    is_active: bool = True
    admins: list[str] = Field(default_factory=list)


class GroupDirectoryEntry(BaseModel):
    entry_id: str
    group_name: str
    segment: GroupDirectorySegment
    category_label: str
    qr_code_url: str
    sort_order: int = 100
    is_enabled: bool = True
    notes: str | None = None


class MemberProfile(BaseModel):
    member_id: str
    member_name: str
    group_id: str
    joined_at: datetime
    tags: list[str] = Field(default_factory=list)
    collected_profile_template: str | None = None
    last_active_at: datetime | None = None


class BlacklistHit(BaseModel):
    hit_id: str
    rule_code: str
    source_message_id: str
    sender_id: str
    chat_id: str
    matched_text: str
    reason: str
    status: BlacklistStatus = "pending_review"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WelcomeTask(BaseModel):
    task_id: str
    trigger_type: WelcomeTriggerType
    staff_user_id: str
    external_user_id: str
    external_user_name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: WelcomeTaskStatus = "pending"
    message_text: str
    delivery_channel: Literal["wecom_customer_welcome"] = "wecom_customer_welcome"
    landing_page_url: str
    welcome_code_present: bool = False
    last_error: str | None = None
    sent_at: datetime | None = None


class BroadcastTask(BaseModel):
    task_id: str
    lead_id: str
    group_id: str
    markdown: str
    status: BroadcastStatus = "draft"
    blocked_reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    scheduled_at: datetime | None = None
    sent_at: datetime | None = None


class FAQEntry(BaseModel):
    faq_code: str
    question: str
    answer: str


class DashboardSummary(BaseModel):
    total_leads: int
    pending_assignment: int
    manual_review: int
    quoting: int
    closed_won: int
    high_priority: int
    supplier_count: int
    top_categories: list[dict[str, Any]] = Field(default_factory=list)


class BotOpsOverview(BaseModel):
    faq_count: int
    active_groups: int
    pending_blacklist_hits: int
    pending_welcome_tasks: int
    sent_broadcasts: int


class BotAction(BaseModel):
    reply_text: str | None = None
    broadcast_template: str | None = None
    target_group_id: str | None = None
    target_member_id: str | None = None
    target_staff_user_id: str | None = None
    landing_page_url: str | None = None
    welcome_code: str | None = None
    notify_internal_users: list[str] = Field(default_factory=list)
    create_lead: bool = False
    escalate: bool = False


class EventLog(BaseModel):
    event_type: str
    source_message_id: str
    detail: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class MessageProcessingResult(BaseModel):
    lead: LeadRecord | None
    bot_action: BotAction
    classification: ClassificationResult
    matches: list[LeadMatch] = Field(default_factory=list)


class LeadReviewUpdate(BaseModel):
    category_code: CategoryCode | None = None
    priority: UrgencyLevel | None = None
    assigned_to: str | None = None
    review_reason: str | None = None
    tags: list[str] | None = None
    next_follow_up_at: datetime | None = None
    status: LeadStatus | None = None


class LeadStatusUpdate(BaseModel):
    status: LeadStatus
    assigned_to: str | None = None
    next_follow_up_at: datetime | None = None


class BroadcastCreateRequest(BaseModel):
    lead_id: str
    group_id: str
    scheduled_at: datetime | None = None


class SchedulerRunRequest(BaseModel):
    run_at: datetime


class GroupDirectoryUpsertRequest(BaseModel):
    group_name: str
    segment: GroupDirectorySegment
    category_label: str
    qr_code_url: str
    sort_order: int = 100
    is_enabled: bool = True
    notes: str | None = None
