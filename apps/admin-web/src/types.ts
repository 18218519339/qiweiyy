export type LeadStatus =
  | "pending_assignment"
  | "manual_review"
  | "assigned"
  | "contacted"
  | "spec_confirmed"
  | "quoting"
  | "negotiating"
  | "closed_won"
  | "closed_lost";

export type AdminUser = {
  username: string;
};

export type LeadItem = {
  lead_id: string;
  source_message_id: string;
  status: LeadStatus;
  assigned_to: string | null;
  priority: "A" | "B" | "C";
  category_code: string;
  customer_type: string;
  summary: string;
  structured_specs: Record<string, unknown>;
  completeness_score: number;
  confidence_score: number;
  tags: string[];
  review_reason: string | null;
  next_follow_up_at: string | null;
  match_count: number;
  created_at: string;
  updated_at: string;
};

export type EventItem = {
  event_type: string;
  source_message_id: string;
  detail: Record<string, unknown>;
  created_at: string;
};

export type MatchItem = {
  supplier_id: string;
  supplier_code: string;
  supplier_name: string;
  score: number;
  score_label: "high" | "medium" | "backup";
  credit_level: string;
  region: string;
  response_eta_hours: number;
  reasons: string[];
};

export type SupplierItem = {
  supplier_id: string;
  supplier_code: string;
  supplier_name: string;
  category_codes: string[];
  regions: string[];
  credit_level: string;
  supply_modes: string[];
  response_eta_hours: number;
  inventory_status: string;
  tags: string[];
};

export type DashboardSummary = {
  total_leads: number;
  pending_assignment: number;
  manual_review: number;
  quoting: number;
  closed_won: number;
  high_priority: number;
  supplier_count: number;
  top_categories: Array<{ category_code: string; count: number }>;
};

export type GroupItem = {
  group_id: string;
  group_name: string;
  category_codes: string[];
  allow_broadcast: boolean;
  qa_only: boolean;
  is_active: boolean;
  admins: string[];
};

export type BlacklistHitItem = {
  hit_id: string;
  rule_code: string;
  source_message_id: string;
  sender_id: string;
  chat_id: string;
  matched_text: string;
  reason: string;
  status: "pending_review" | "confirmed" | "dismissed";
  created_at: string;
};

export type WelcomeTaskItem = {
  task_id: string;
  trigger_type: "external_contact";
  staff_user_id: string;
  external_user_id: string;
  external_user_name: string;
  created_at: string;
  status: "pending" | "sent" | "failed" | "ignored";
  message_text: string;
  delivery_channel: "wecom_customer_welcome";
  landing_page_url: string;
  welcome_code_present: boolean;
  last_error: string | null;
  sent_at: string | null;
};

export type GroupDirectoryEntryItem = {
  entry_id: string;
  group_name: string;
  segment: "B" | "C";
  category_label: string;
  qr_code_url: string;
  sort_order: number;
  is_enabled: boolean;
  notes: string | null;
};

export type BroadcastTaskItem = {
  task_id: string;
  lead_id: string;
  group_id: string;
  markdown: string;
  status: "draft" | "queued" | "sent" | "blocked";
  blocked_reason: string | null;
  created_at: string;
  scheduled_at: string | null;
  sent_at: string | null;
};

export type BotOpsOverview = {
  faq_count: number;
  active_groups: number;
  pending_blacklist_hits: number;
  pending_welcome_tasks: number;
  sent_broadcasts: number;
};

export type SystemConfigItem = {
  environment: string;
  api_prefix: string;
  use_mock_adapters: boolean;
  im_gateway_mode: string;
  active_integration?: string;
  openclaw_enabled: boolean;
  openclaw_base_url: string;
  openclaw_outbound_enabled: boolean;
  wecom_enabled?: boolean;
  wecom_callback_configured?: boolean;
  wecom_customer_welcome_enabled?: boolean;
  wecom_group_mass_enabled?: boolean;
  wecom_group_mass_configured?: boolean;
  wecom_corp_id?: string;
  wecom_agent_id?: string;
};
