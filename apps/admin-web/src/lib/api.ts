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
  SystemConfigItem,
  WelcomeTaskItem,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE?.trim();
const LOCAL_DEV_API_BASES = ["http://127.0.0.1:8000/api/v1", "http://127.0.0.1:8004/api/v1"];
let resolvedApiBasePromise: Promise<string> | null = null;

function normalizeApiBase(apiBase: string): string {
  return apiBase.trim().replace(/\/+$/, "");
}

function readApiBaseOverride(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  const params = new URLSearchParams(window.location.search);
  const apiBase = params.get("apiBase");
  return apiBase ? normalizeApiBase(apiBase) : null;
}

function getApiBaseCandidates(): string[] {
  const candidates = [readApiBaseOverride(), API_BASE, ...LOCAL_DEV_API_BASES]
    .filter((candidate): candidate is string => Boolean(candidate))
    .map(normalizeApiBase);

  return [...new Set(candidates)];
}

async function probeApiBase(apiBase: string): Promise<boolean> {
  try {
    const response = await fetch(`${apiBase}/health`, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    return response.ok;
  } catch {
    return false;
  }
}

async function resolveApiBase(): Promise<string> {
  if (resolvedApiBasePromise) {
    return resolvedApiBasePromise;
  }

  resolvedApiBasePromise = (async () => {
    for (const apiBase of getApiBaseCandidates()) {
      if (await probeApiBase(apiBase)) {
        return apiBase;
      }
    }

    return normalizeApiBase(API_BASE ?? LOCAL_DEV_API_BASES[0]);
  })();

  return resolvedApiBasePromise;
}

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

function withDefaultInit(init?: RequestInit): RequestInit {
  const method = init?.method?.toUpperCase() ?? "GET";
  if (method === "GET") {
    return { cache: "no-store", ...init };
  }
  return init ?? {};
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const apiBase = await resolveApiBase();
  return parseJson(await fetch(`${apiBase}${path}`, withDefaultInit(init)));
}

export async function fetchHealth(): Promise<{ status: string }> {
  return requestJson("/health");
}

export async function fetchLeads(): Promise<{ items: LeadItem[] }> {
  return requestJson("/leads");
}

export async function fetchEvents(): Promise<{ items: EventItem[] }> {
  return requestJson("/events");
}

export async function fetchSystemConfig(): Promise<SystemConfigItem> {
  return requestJson("/system/config");
}

export async function fetchSuppliers(): Promise<{ items: SupplierItem[] }> {
  return requestJson("/suppliers");
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  return requestJson("/dashboard/summary");
}

export async function fetchBotOpsOverview(): Promise<BotOpsOverview> {
  return requestJson("/bot-ops/overview");
}

export async function fetchGroups(): Promise<{ items: GroupItem[] }> {
  return requestJson("/bot-ops/groups");
}

export async function fetchBlacklistHits(): Promise<{ items: BlacklistHitItem[] }> {
  return requestJson("/bot-ops/blacklist");
}

export async function fetchWelcomeTasks(): Promise<{ items: WelcomeTaskItem[] }> {
  return requestJson("/bot-ops/welcome-tasks");
}

export async function fetchBroadcastTasks(): Promise<{ items: BroadcastTaskItem[] }> {
  return requestJson("/bot-ops/broadcasts");
}

export async function createBroadcastTask(payload: { lead_id: string; group_id: string; scheduled_at?: string | null }): Promise<BroadcastTaskItem> {
  return requestJson("/bot-ops/broadcasts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
}

export async function runDueScheduler(run_at: string): Promise<{ triggered_count: number }> {
  return requestJson("/bot-ops/scheduler/run-due", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_at }),
    });
}

export async function fetchLeadMatches(leadId: string): Promise<{ items: MatchItem[] }> {
  return requestJson(`/leads/${leadId}/matches`);
}

export async function reviewLead(
  leadId: string,
  payload: Partial<Pick<LeadItem, "category_code" | "priority" | "assigned_to" | "review_reason" | "tags" | "status" | "next_follow_up_at">>,
): Promise<LeadItem> {
  return requestJson(`/leads/${leadId}/review`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
}

export async function updateLeadStatus(
  leadId: string,
  payload: Pick<LeadItem, "status"> & Partial<Pick<LeadItem, "assigned_to" | "next_follow_up_at">>,
): Promise<LeadItem> {
  return requestJson(`/leads/${leadId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
}
