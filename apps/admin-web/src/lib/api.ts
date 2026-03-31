import type {
  BlacklistHitItem,
  BotOpsOverview,
  BroadcastTaskItem,
  DashboardSummary,
  EventItem,
  GroupItem,
  LeadItem,
  MatchItem,
  SupplierItem,
  WelcomeTaskItem,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000/api/v1";

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function fetchHealth(): Promise<{ status: string }> {
  return parseJson(await fetch(`${API_BASE}/health`));
}

export async function fetchLeads(): Promise<{ items: LeadItem[] }> {
  return parseJson(await fetch(`${API_BASE}/leads`));
}

export async function fetchEvents(): Promise<{ items: EventItem[] }> {
  return parseJson(await fetch(`${API_BASE}/events`));
}

export async function fetchSuppliers(): Promise<{ items: SupplierItem[] }> {
  return parseJson(await fetch(`${API_BASE}/suppliers`));
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  return parseJson(await fetch(`${API_BASE}/dashboard/summary`));
}

export async function fetchBotOpsOverview(): Promise<BotOpsOverview> {
  return parseJson(await fetch(`${API_BASE}/bot-ops/overview`));
}

export async function fetchGroups(): Promise<{ items: GroupItem[] }> {
  return parseJson(await fetch(`${API_BASE}/bot-ops/groups`));
}

export async function fetchBlacklistHits(): Promise<{ items: BlacklistHitItem[] }> {
  return parseJson(await fetch(`${API_BASE}/bot-ops/blacklist`));
}

export async function fetchWelcomeTasks(): Promise<{ items: WelcomeTaskItem[] }> {
  return parseJson(await fetch(`${API_BASE}/bot-ops/welcome-tasks`));
}

export async function fetchBroadcastTasks(): Promise<{ items: BroadcastTaskItem[] }> {
  return parseJson(await fetch(`${API_BASE}/bot-ops/broadcasts`));
}

export async function createBroadcastTask(payload: { lead_id: string; group_id: string; scheduled_at?: string | null }): Promise<BroadcastTaskItem> {
  return parseJson(
    await fetch(`${API_BASE}/bot-ops/broadcasts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}

export async function runDueScheduler(run_at: string): Promise<{ triggered_count: number }> {
  return parseJson(
    await fetch(`${API_BASE}/bot-ops/scheduler/run-due`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_at }),
    }),
  );
}

export async function fetchLeadMatches(leadId: string): Promise<{ items: MatchItem[] }> {
  return parseJson(await fetch(`${API_BASE}/leads/${leadId}/matches`));
}

export async function reviewLead(
  leadId: string,
  payload: Partial<Pick<LeadItem, "category_code" | "priority" | "assigned_to" | "review_reason" | "tags" | "status" | "next_follow_up_at">>,
): Promise<LeadItem> {
  return parseJson(
    await fetch(`${API_BASE}/leads/${leadId}/review`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}

export async function updateLeadStatus(
  leadId: string,
  payload: Pick<LeadItem, "status"> & Partial<Pick<LeadItem, "assigned_to" | "next_follow_up_at">>,
): Promise<LeadItem> {
  return parseJson(
    await fetch(`${API_BASE}/leads/${leadId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}
