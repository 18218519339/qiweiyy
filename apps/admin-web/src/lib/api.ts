import type {
  AdminUser,
  BlacklistHitItem,
  BotOpsOverview,
  BroadcastTaskItem,
  DashboardSummary,
  EventItem,
  GroupDirectoryEntryItem,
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
let unauthorizedHandler: (() => void) | null = null;

export class UnauthorizedError extends Error {
  constructor(message = "Authentication required") {
    super(message);
    this.name = "UnauthorizedError";
  }
}

type RequestOptions = {
  allowUnauthorized?: boolean;
};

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
      credentials: "include",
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

async function parseJson<T>(response: Response, options?: RequestOptions): Promise<T> {
  if (response.status === 401) {
    if (!options?.allowUnauthorized) {
      unauthorizedHandler?.();
    }
    throw new UnauthorizedError();
  }
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

function withDefaultInit(init?: RequestInit): RequestInit {
  const method = init?.method?.toUpperCase() ?? "GET";
  const baseInit: RequestInit = { credentials: "include", ...init };
  if (method === "GET") {
    return { cache: "no-store", ...baseInit };
  }
  return baseInit;
}

async function requestJson<T>(path: string, init?: RequestInit, options?: RequestOptions): Promise<T> {
  const apiBase = await resolveApiBase();
  return parseJson(await fetch(`${apiBase}${path}`, withDefaultInit(init)), options);
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export async function fetchHealth(): Promise<{ status: string }> {
  return requestJson("/health");
}

export async function fetchCurrentAdmin(): Promise<AdminUser> {
  return requestJson("/auth/me", undefined, { allowUnauthorized: true });
}

export async function loginAdmin(username: string, password: string): Promise<AdminUser> {
  return requestJson(
    "/auth/login",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    },
    { allowUnauthorized: true },
  );
}

export async function logoutAdmin(): Promise<{ ok: boolean }> {
  return requestJson(
    "/auth/logout",
    {
      method: "POST",
    },
    { allowUnauthorized: true },
  );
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

export async function fetchGroupDirectory(): Promise<{ items: GroupDirectoryEntryItem[] }> {
  return requestJson("/bot-ops/group-directory");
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

export async function createGroupDirectoryEntry(
  payload: Omit<GroupDirectoryEntryItem, "entry_id">,
): Promise<GroupDirectoryEntryItem> {
  return requestJson("/bot-ops/group-directory", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function updateGroupDirectoryEntry(
  entryId: string,
  payload: Omit<GroupDirectoryEntryItem, "entry_id">,
): Promise<GroupDirectoryEntryItem> {
  return requestJson(`/bot-ops/group-directory/${entryId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function deleteGroupDirectoryEntry(entryId: string): Promise<void> {
  const apiBase = await resolveApiBase();
  const response = await fetch(`${apiBase}/bot-ops/group-directory/${entryId}`, withDefaultInit({ method: "DELETE" }));
  if (response.status === 401) {
    unauthorizedHandler?.();
    throw new UnauthorizedError();
  }
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
}

export async function getPublicDirectoryPreviewUrl(): Promise<string> {
  const apiBase = await resolveApiBase();
  return `${apiBase.replace(/\/api\/v1$/, "")}/directory/groups`;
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
