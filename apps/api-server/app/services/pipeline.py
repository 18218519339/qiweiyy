from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from app.adapters.interfaces import AIClassifier, AuditStorage, IMGateway
from app.contracts import (
    BlacklistHit,
    BotAction,
    BotOpsOverview,
    BroadcastCreateRequest,
    BroadcastTask,
    DashboardSummary,
    EventLog,
    ExternalContactEvent,
    FAQEntry,
    GroupDirectoryEntry,
    GroupDirectoryUpsertRequest,
    GroupProfile,
    InboundMessage,
    LeadMatch,
    LeadRecord,
    LeadReviewUpdate,
    LeadStatusUpdate,
    MemberEvent,
    MessageProcessingResult,
    SchedulerRunRequest,
    SupplierProfile,
    WelcomeTask,
)
from app.repositories.memory import MemoryStore


class MessagePipelineService:
    def __init__(
        self,
        store: MemoryStore,
        classifier: AIClassifier,
        im_gateway: IMGateway,
        audit_storage: AuditStorage,
    ) -> None:
        self.store = store
        self.classifier = classifier
        self.im_gateway = im_gateway
        self.audit_storage = audit_storage

    def process_message(self, message: InboundMessage) -> MessageProcessingResult:
        self._append_event("message_ingested", message.source_message_id, {"source": message.source, "chat_id": message.chat_id})

        blacklist_hit = self._detect_blacklist_hit(message)
        if blacklist_hit is not None:
            self.store.blacklist_hits.append(blacklist_hit)
            action = BotAction(
                reply_text="消息因命中黑名单规则，已转人工审核。",
                notify_internal_users=["ops_risk_queue"],
                create_lead=False,
                escalate=True,
            )
            self.im_gateway.send_reply(message, action)
            self.im_gateway.notify_internal(action.notify_internal_users, action)
            self._append_event(
                "blacklist_hit",
                message.source_message_id,
                {"rule_code": blacklist_hit.rule_code, "hit_id": blacklist_hit.hit_id},
            )
            return MessageProcessingResult(
                lead=None,
                bot_action=action,
                classification=self.classifier.classify_message(message),
                matches=[],
            )

        classification = self.classifier.classify_message(message)
        if "faq" in classification.risk_flags:
            answer = self._get_faq_answer(str(classification.structured_specs.get("intent") or "pricing_help"))
            action = BotAction(reply_text=answer.answer, create_lead=False, escalate=False)
            self.im_gateway.send_reply(message, action)
            self._append_event(
                "faq_replied",
                message.source_message_id,
                {"faq_code": answer.faq_code, "intent": classification.structured_specs.get("intent")},
            )
            return MessageProcessingResult(lead=None, bot_action=action, classification=classification, matches=[])

        status = "manual_review" if classification.confidence_score < 0.5 else "pending_assignment"
        review_reason = "low_confidence" if status == "manual_review" else None
        lead = self._create_lead(message, classification, status=status, review_reason=review_reason)
        matches = self._build_matches(lead)
        self.store.matches[lead.lead_id] = matches
        lead.match_count = len(matches)
        lead.updated_at = datetime.now(timezone.utc)

        if status == "manual_review":
            action = BotAction(
                reply_text="已收到消息，系统正在转人工复核。",
                notify_internal_users=["manual_review_queue"],
                create_lead=True,
                escalate=True,
            )
            event_type = "manual_review_queued"
        else:
            action = BotAction(
                reply_text="已识别到高意向需求，专员会尽快联系您。",
                notify_internal_users=[self._pick_assignee(lead.category_code)],
                create_lead=True,
                escalate=False,
            )
            event_type = "lead_created"

        self.im_gateway.send_reply(message, action)
        if action.notify_internal_users:
            self.im_gateway.notify_internal(action.notify_internal_users, action)
        self._append_event(event_type, message.source_message_id, {"lead_id": lead.lead_id, "match_count": len(matches)})
        return MessageProcessingResult(lead=lead, bot_action=action, classification=classification, matches=matches)

    def process_member_event(self, event: MemberEvent, *, allow_group_welcome: bool = False) -> dict[str, Any]:
        if allow_group_welcome:
            self._append_event(
                "member_joined",
                event.source_event_id,
                {"group_id": event.group_id, "member_id": event.member_id, "scheduled_tasks": 1},
            )
            return {"scheduled_tasks": 1, "member_id": event.member_id}
        self._append_event(
            "ignored_group_welcome_disabled",
            event.source_event_id,
            {"group_id": event.group_id, "member_id": event.member_id, "reason": "group_welcome_disabled"},
        )
        return {"scheduled_tasks": 0, "member_id": event.member_id, "reason": "group_welcome_disabled"}

    def process_external_contact_event(self, event: ExternalContactEvent, landing_page_url: str) -> dict[str, Any]:
        task = WelcomeTask(
            task_id=f"welcome-{len(self.store.welcome_tasks) + 1:03d}",
            trigger_type="external_contact",
            staff_user_id=event.staff_user_id,
            external_user_id=event.external_user_id,
            external_user_name=event.external_user_name,
            message_text=self._build_customer_welcome_message(landing_page_url),
            landing_page_url=landing_page_url,
            welcome_code_present=bool(event.welcome_code),
        )
        self.store.welcome_tasks.append(task)
        self._append_event(
            "external_contact_added",
            event.source_event_id,
            {
                "staff_user_id": event.staff_user_id,
                "external_user_id": event.external_user_id,
                "welcome_code_present": bool(event.welcome_code),
            },
        )

        action = BotAction(
            reply_text=task.message_text,
            target_member_id=event.external_user_id,
            target_staff_user_id=event.staff_user_id,
            landing_page_url=landing_page_url,
            welcome_code=event.welcome_code,
        )
        try:
            self.im_gateway.send_customer_welcome(action)
        except ValueError as exc:
            task.status = "failed"
            task.last_error = str(exc)
            self._append_event(
                "customer_welcome_failed",
                task.task_id,
                {
                    "staff_user_id": task.staff_user_id,
                    "external_user_id": task.external_user_id,
                    "error": str(exc),
                },
            )
            return {
                "welcome_task_id": task.task_id,
                "welcome_status": task.status,
                "external_user_id": task.external_user_id,
            }

        task.status = "sent"
        task.sent_at = event.occurred_at
        task.last_error = None
        self._append_event(
            "customer_welcome_sent",
            task.task_id,
            {
                "staff_user_id": task.staff_user_id,
                "external_user_id": task.external_user_id,
                "landing_page_url": landing_page_url,
            },
        )
        return {
            "welcome_task_id": task.task_id,
            "welcome_status": task.status,
            "external_user_id": task.external_user_id,
        }

    def create_broadcast(self, request: BroadcastCreateRequest) -> BroadcastTask:
        lead = self._require_lead(request.lead_id)
        group = self._require_group(request.group_id)
        markdown = self._build_markdown_broadcast(lead)
        task = BroadcastTask(
            task_id=f"broadcast-{len(self.store.broadcast_tasks) + 1:03d}",
            lead_id=lead.lead_id,
            group_id=group.group_id,
            markdown=markdown,
            status="queued",
            scheduled_at=request.scheduled_at,
        )
        if not group.allow_broadcast or group.qa_only:
            task.status = "blocked"
            task.blocked_reason = "group_broadcast_disabled"
        elif request.scheduled_at is None or request.scheduled_at <= datetime.now(timezone.utc):
            self._deliver_broadcast(task, delivered_at=datetime.now(timezone.utc))
        self.store.broadcast_tasks.append(task)
        self._append_event("broadcast_created", lead.source_message_id, {"task_id": task.task_id, "status": task.status})
        return task

    def run_due_scheduler(self, request: SchedulerRunRequest) -> dict[str, Any]:
        triggered_count = 0
        for task in self.store.broadcast_tasks:
            if task.status == "queued" and task.scheduled_at is not None and task.scheduled_at <= request.run_at:
                self._deliver_broadcast(task, delivered_at=request.run_at)
                triggered_count += 1

        self._append_event("scheduler_run", f"scheduler-{request.run_at.isoformat()}", {"triggered_count": triggered_count})
        return {"triggered_count": triggered_count}

    def list_leads(self) -> list[LeadRecord]:
        return list(self.store.leads)

    def list_events(self) -> list[EventLog]:
        return list(self.store.events)

    def list_suppliers(self) -> list[SupplierProfile]:
        return list(self.store.suppliers)

    def list_groups(self) -> list[GroupProfile]:
        return list(self.store.groups)

    def list_blacklist_hits(self) -> list[BlacklistHit]:
        return list(self.store.blacklist_hits)

    def list_welcome_tasks(self) -> list[WelcomeTask]:
        return list(self.store.welcome_tasks)

    def list_group_directory(self) -> list[GroupDirectoryEntry]:
        return sorted(self.store.group_directory_entries, key=lambda item: (item.sort_order, item.group_name))

    def list_public_group_directory(self) -> list[GroupDirectoryEntry]:
        return [item for item in self.list_group_directory() if item.is_enabled]

    def get_public_group_directory_entry(self, entry_id: str) -> GroupDirectoryEntry:
        for item in self.list_public_group_directory():
            if item.entry_id == entry_id:
                return item
        raise KeyError(entry_id)

    def create_group_directory_entry(self, payload: GroupDirectoryUpsertRequest) -> GroupDirectoryEntry:
        entry = GroupDirectoryEntry(
            entry_id=f"dir-{len(self.store.group_directory_entries) + 1:03d}",
            **payload.model_dump(),
        )
        self.store.group_directory_entries.append(entry)
        self._append_event("group_directory_created", entry.entry_id, entry.model_dump(mode="json"))
        return entry

    def update_group_directory_entry(self, entry_id: str, payload: GroupDirectoryUpsertRequest) -> GroupDirectoryEntry:
        entry = self._require_group_directory_entry(entry_id)
        for key, value in payload.model_dump().items():
            setattr(entry, key, value)
        self._append_event("group_directory_updated", entry.entry_id, entry.model_dump(mode="json"))
        return entry

    def delete_group_directory_entry(self, entry_id: str) -> None:
        self._require_group_directory_entry(entry_id)
        self.store.group_directory_entries = [item for item in self.store.group_directory_entries if item.entry_id != entry_id]
        self._append_event("group_directory_deleted", entry_id, {"entry_id": entry_id})

    def list_broadcasts(self) -> list[BroadcastTask]:
        return list(self.store.broadcast_tasks)

    def get_bot_ops_overview(self) -> BotOpsOverview:
        return BotOpsOverview(
            faq_count=len(self.store.faq_entries),
            active_groups=sum(1 for group in self.store.groups if group.is_active),
            pending_blacklist_hits=sum(1 for hit in self.store.blacklist_hits if hit.status == "pending_review"),
            pending_welcome_tasks=sum(1 for task in self.store.welcome_tasks if task.status == "pending"),
            sent_broadcasts=sum(1 for task in self.store.broadcast_tasks if task.status == "sent"),
        )

    def get_lead_matches(self, lead_id: str) -> list[LeadMatch]:
        lead = self._require_lead(lead_id)
        if lead_id not in self.store.matches:
            self.store.matches[lead_id] = self._build_matches(lead)
        return self.store.matches[lead_id]

    def review_lead(self, lead_id: str, update: LeadReviewUpdate) -> LeadRecord:
        lead = self._require_lead(lead_id)
        payload = update.model_dump(exclude_unset=True)
        for key, value in payload.items():
            setattr(lead, key, value)
        if payload.get("assigned_to") and lead.status == "manual_review":
            lead.status = "assigned"
        lead.updated_at = datetime.now(timezone.utc)
        self.store.matches[lead_id] = self._build_matches(lead)
        lead.match_count = len(self.store.matches[lead_id])
        self._append_event("lead_reviewed", lead.source_message_id, {"lead_id": lead_id, "fields": sorted(payload.keys())})
        return lead

    def update_lead_status(self, lead_id: str, update: LeadStatusUpdate) -> LeadRecord:
        lead = self._require_lead(lead_id)
        lead.status = update.status
        if update.assigned_to is not None:
            lead.assigned_to = update.assigned_to
        if update.next_follow_up_at is not None:
            lead.next_follow_up_at = update.next_follow_up_at
        lead.updated_at = datetime.now(timezone.utc)
        self._append_event("lead_status_updated", lead.source_message_id, {"lead_id": lead_id, "status": update.status})
        return lead

    def get_dashboard_summary(self) -> DashboardSummary:
        counter = Counter(lead.status for lead in self.store.leads)
        categories = Counter(lead.category_code for lead in self.store.leads if lead.category_code not in {"FAQ", "UNKNOWN"})
        return DashboardSummary(
            total_leads=len(self.store.leads),
            pending_assignment=counter["pending_assignment"],
            manual_review=counter["manual_review"],
            quoting=counter["quoting"],
            closed_won=counter["closed_won"],
            high_priority=sum(1 for lead in self.store.leads if lead.priority == "A"),
            supplier_count=len(self.store.suppliers),
            top_categories=[{"category_code": code, "count": count} for code, count in categories.most_common(5)],
        )

    def _create_lead(self, message: InboundMessage, classification, status: str, review_reason: str | None) -> LeadRecord:
        now = datetime.now(timezone.utc)
        lead = LeadRecord(
            lead_id=self._generate_lead_id(classification.category_code, message.sent_at, classification.urgency_level),
            source_message_id=message.source_message_id,
            status=status,
            assigned_to=None if status == "manual_review" else self._pick_assignee(classification.category_code),
            priority=classification.urgency_level,
            category_code=classification.category_code,
            customer_type=classification.customer_type,
            summary=message.content[:120],
            structured_specs=classification.structured_specs,
            completeness_score=classification.completeness_score,
            confidence_score=classification.confidence_score,
            tags=[
                f"customer:{classification.customer_type}",
                f"category:{classification.category_code}",
                f"priority:{classification.urgency_level}",
            ],
            review_reason=review_reason,
            next_follow_up_at=now + timedelta(hours=4 if classification.urgency_level == "A" else 24),
            match_count=0,
            created_at=now,
            updated_at=now,
        )
        self.store.leads.append(lead)
        self.audit_storage.append("lead_upserted", lead.model_dump(mode="json"))
        return lead

    def _build_matches(self, lead: LeadRecord) -> list[LeadMatch]:
        region = str(lead.structured_specs.get("delivery_region") or lead.structured_specs.get("region") or "华东")
        matches: list[LeadMatch] = []
        for supplier in self.store.suppliers:
            if lead.category_code not in supplier.category_codes:
                continue
            score = 40
            reasons = [f"品类匹配:{lead.category_code}"]
            if region in supplier.regions:
                score += 20
                reasons.append(f"区域匹配:{region}")
            if lead.priority == "A" and supplier.inventory_status == "spot":
                score += 15
                reasons.append("现货可交付")
            credit_bonus = {"S": 20, "A": 15, "B": 10, "C": 5, "D": 0}[supplier.credit_level]
            score += credit_bonus
            reasons.append(f"信用等级:{supplier.credit_level}")
            if lead.completeness_score >= 80:
                score += 10
                reasons.append("规格完整")

            score = min(score, 98)
            score_label = "high" if score >= 80 else "medium" if score >= 60 else "backup"
            matches.append(
                LeadMatch(
                    supplier_id=supplier.supplier_id,
                    supplier_code=supplier.supplier_code,
                    supplier_name=supplier.supplier_name,
                    score=score,
                    score_label=score_label,
                    credit_level=supplier.credit_level,
                    region=supplier.regions[0],
                    response_eta_hours=supplier.response_eta_hours,
                    reasons=reasons,
                )
            )
        matches.sort(key=lambda item: item.score, reverse=True)
        return matches[:5]

    def _detect_blacklist_hit(self, message: InboundMessage) -> BlacklistHit | None:
        content_lower = message.content.lower()
        rules = [
            ("external_contact", ["wx:", "wechat", "v:"], "检测到外部联系方式"),
            ("ad_noise", ["discount", "loan", "invoice"], "检测到广告或噪音关键词"),
        ]
        for rule_code, patterns, reason in rules:
            for pattern in patterns:
                if pattern in content_lower:
                    return BlacklistHit(
                        hit_id=f"bl-{len(self.store.blacklist_hits) + 1:03d}",
                        rule_code=rule_code,
                        source_message_id=message.source_message_id,
                        sender_id=message.sender_id,
                        chat_id=message.chat_id,
                        matched_text=pattern,
                        reason=reason,
                    )
        return None

    def _get_faq_answer(self, intent: str) -> FAQEntry:
        mapping = {
            "pricing_help": "faq_pricing",
            "join_group_help": "faq_join_group",
            "publish_demand_help": "faq_publish_demand",
        }
        target_code = mapping.get(intent, "faq_pricing")
        for item in self.store.faq_entries:
            if item.faq_code == target_code:
                return item
        raise KeyError(target_code)

    @staticmethod
    def _build_customer_welcome_message(landing_page_url: str) -> str:
        return (
            "欢迎添加企业微信。"
            "我们整理了当前需求群导航页，您可以点击群名称查看对应二维码并扫码进群："
            f"{landing_page_url}"
        )
        return (
            "欢迎添加企业微信。"
            "我们整理了当前需求群导航页，您可以按品类查看对应群二维码并扫码进群："
            f"{landing_page_url}"
        )

    def _deliver_broadcast(self, task: BroadcastTask, delivered_at: datetime) -> None:
        action = BotAction(broadcast_template=task.markdown, target_group_id=task.group_id)
        self.im_gateway.send_broadcast(action)
        task.status = "sent"
        task.sent_at = delivered_at
        self._append_event("broadcast_sent", task.task_id, {"lead_id": task.lead_id, "group_id": task.group_id})

    def _build_markdown_broadcast(self, lead: LeadRecord) -> str:
        model = lead.structured_specs.get("model", "unknown")
        quantity = lead.structured_specs.get("quantity", "n/a")
        region = lead.structured_specs.get("delivery_region", "n/a")
        return "\n".join(
            [
                "### 需求播报",
                f"- 线索编号：{lead.lead_id}",
                f"- 品类：{lead.category_code}",
                f"- 型号：{model}",
                f"- 数量：{quantity}",
                f"- 区域：{region}",
                f"- 优先级：{lead.priority}",
                '- 响应方式：群内回复“我要报价”或联系已分配专员',
            ]
        )

    def _append_event(self, event_type: str, source_message_id: str, detail: dict[str, Any]) -> None:
        event = EventLog(
            event_type=event_type,
            source_message_id=source_message_id,
            detail=detail,
            created_at=datetime.now(timezone.utc),
        )
        self.store.events.append(event)
        self.audit_storage.append(event_type, event.model_dump(mode="json"))

    def _require_lead(self, lead_id: str) -> LeadRecord:
        for lead in self.store.leads:
            if lead.lead_id == lead_id:
                return lead
        raise KeyError(lead_id)

    def _require_group(self, group_id: str) -> GroupProfile:
        for group in self.store.groups:
            if group.group_id == group_id:
                return group
        raise KeyError(group_id)

    def _require_group_directory_entry(self, entry_id: str) -> GroupDirectoryEntry:
        for entry in self.store.group_directory_entries:
            if entry.entry_id == entry_id:
                return entry
        raise KeyError(entry_id)

    def _generate_lead_id(self, category_code: str, sent_at: datetime, urgency: str) -> str:
        date_code = sent_at.astimezone(timezone.utc).strftime("%y%m%d")
        same_day_count = sum(1 for lead in self.store.leads if lead.lead_id.startswith(f"{category_code}-{date_code}-")) + 1
        return f"{category_code}-{date_code}-{same_day_count:03d}-{urgency}"

    @staticmethod
    def _pick_assignee(category_code: str) -> str:
        mapping = {
            "CPU": "sales_cpu_001",
            "GPU": "sales_gpu_001",
            "MEM": "sales_mem_001",
            "SVR": "sales_server_001",
            "ACC": "sales_accessory_001",
            "CHP": "sales_chip_001",
        }
        return mapping.get(category_code, "sales_triage_001")
