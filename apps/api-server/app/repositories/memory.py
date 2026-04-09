from __future__ import annotations

from dataclasses import dataclass, field

from app.contracts import (
    BlacklistHit,
    BroadcastTask,
    EventLog,
    FAQEntry,
    GroupDirectoryEntry,
    GroupProfile,
    LeadMatch,
    LeadRecord,
    MemberProfile,
    SupplierProfile,
    WelcomeTask,
)


@dataclass(slots=True)
class MemoryStore:
    leads: list[LeadRecord] = field(default_factory=list)
    events: list[EventLog] = field(default_factory=list)
    suppliers: list[SupplierProfile] = field(default_factory=list)
    matches: dict[str, list[LeadMatch]] = field(default_factory=dict)
    groups: list[GroupProfile] = field(default_factory=list)
    group_directory_entries: list[GroupDirectoryEntry] = field(default_factory=list)
    members: list[MemberProfile] = field(default_factory=list)
    blacklist_hits: list[BlacklistHit] = field(default_factory=list)
    welcome_tasks: list[WelcomeTask] = field(default_factory=list)
    broadcast_tasks: list[BroadcastTask] = field(default_factory=list)
    faq_entries: list[FAQEntry] = field(default_factory=list)
    processed_wecom_event_keys: set[str] = field(default_factory=set)
    wecom_group_members: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    wecom_group_owners: dict[str, str] = field(default_factory=dict)
    wecom_group_mass_daily_keys: set[str] = field(default_factory=set)

    def reset(self) -> None:
        self.leads.clear()
        self.events.clear()
        self.suppliers.clear()
        self.matches.clear()
        self.groups.clear()
        self.group_directory_entries.clear()
        self.members.clear()
        self.blacklist_hits.clear()
        self.welcome_tasks.clear()
        self.broadcast_tasks.clear()
        self.faq_entries.clear()
        self.processed_wecom_event_keys.clear()
        self.wecom_group_members.clear()
        self.wecom_group_owners.clear()
        self.wecom_group_mass_daily_keys.clear()
