from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["console"])


@router.get("/console", response_class=HTMLResponse)
def zero_build_console() -> str:
    return """<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>项目基础零构建控制台 / Project Foundation Console</title>
    <style>
      :root {
        color-scheme: light;
        --bg: #f3f6fb;
        --panel: #ffffff;
        --text: #14213d;
        --muted: #5c677d;
        --line: #dbe2ea;
        --accent: #0f766e;
        --accent-soft: #dff7f3;
        --warn: #b45309;
        --danger: #b91c1c;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
        background: linear-gradient(180deg, #eef4ff 0%, var(--bg) 100%);
        color: var(--text);
      }
      header {
        padding: 20px 28px;
        background: #0b1220;
        color: #fff;
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
      header h1 { margin: 0; font-size: 22px; }
      main {
        padding: 24px;
        display: grid;
        gap: 18px;
      }
      .grid {
        display: grid;
        gap: 16px;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      }
      .card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 16px;
        padding: 16px 18px;
        box-shadow: 0 8px 30px rgba(15, 23, 42, 0.05);
      }
      .card h2, .card h3 {
        margin: 0 0 12px 0;
        font-size: 16px;
      }
      .stat {
        font-size: 28px;
        font-weight: 700;
      }
      .muted {
        color: var(--muted);
        font-size: 13px;
      }
      .layout-2 {
        display: grid;
        gap: 16px;
        grid-template-columns: 1.2fr 1fr;
      }
      .layout-2-bottom {
        display: grid;
        gap: 16px;
        grid-template-columns: 1fr 1fr;
      }
      table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
      }
      th, td {
        text-align: left;
        padding: 10px 8px;
        border-bottom: 1px solid var(--line);
        vertical-align: top;
      }
      th { color: var(--muted); font-weight: 600; }
      .badge {
        display: inline-flex;
        align-items: center;
        padding: 2px 10px;
        border-radius: 999px;
        background: var(--accent-soft);
        color: var(--accent);
        font-size: 12px;
        font-weight: 700;
      }
      .badge.warn { background: #fff1d6; color: var(--warn); }
      .badge.danger { background: #fee2e2; color: var(--danger); }
      .toolbar {
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        margin-bottom: 12px;
      }
      .scroll-panel {
        max-height: min(42vh, 360px);
        overflow-y: auto;
        padding-right: 8px;
      }
      .scroll-table {
        max-height: min(44vh, 380px);
        overflow-y: auto;
      }
      select, button {
        border-radius: 10px;
        border: 1px solid var(--line);
        padding: 10px 12px;
        font-size: 14px;
      }
      button {
        cursor: pointer;
        background: var(--accent);
        color: #fff;
        border-color: var(--accent);
      }
      button.secondary {
        background: #fff;
        color: var(--text);
      }
      pre {
        margin: 0;
        padding: 12px;
        background: #0f172a;
        color: #e2e8f0;
        border-radius: 12px;
        overflow: auto;
        white-space: pre-wrap;
        font-size: 12px;
      }
      @media (max-width: 980px) {
        .layout-2, .layout-2-bottom { grid-template-columns: 1fr; }
        .scroll-panel { max-height: min(36vh, 280px); }
        .scroll-table { max-height: min(38vh, 300px); }
      }
    </style>
  </head>
  <body>
    <header>
      <h1>项目基础零构建控制台 / Project Foundation Console</h1>
      <div id="health" class="badge">Loading</div>
    </header>
    <main>
      <section class="grid">
        <div class="card"><div class="muted">Leads</div><div class="stat" id="stat-leads">0</div></div>
        <div class="card"><div class="muted">Manual Review</div><div class="stat" id="stat-review">0</div></div>
        <div class="card"><div class="muted">Blacklist Hits</div><div class="stat" id="stat-blacklist">0</div></div>
        <div class="card"><div class="muted">Welcome Tasks</div><div class="stat" id="stat-welcome">0</div></div>
        <div class="card"><div class="muted">Broadcasts Sent</div><div class="stat" id="stat-broadcasts">0</div></div>
      </section>

      <section class="grid">
        <div class="card"><div class="muted">Gateway Mode</div><div class="stat" id="gateway-mode">--</div></div>
        <div class="card"><div class="muted">OpenClaw Ingress</div><div class="stat" id="openclaw-enabled">--</div></div>
        <div class="card"><div class="muted">OpenClaw Outbound</div><div class="stat" id="openclaw-outbound">--</div></div>
      </section>

      <section class="card">
        <h2>Broadcast Actions</h2>
        <div class="toolbar">
          <select id="lead-select"></select>
          <select id="group-select"></select>
          <button id="broadcast-btn">发送 Markdown 播报 / Send Markdown Broadcast</button>
          <button id="scheduler-btn" class="secondary">Run Due Tasks</button>
        </div>
        <div class="muted">This console talks to the existing mock MVP APIs directly and keeps long result sets inside local scroll panels.</div>
      </section>

      <section class="layout-2">
        <div class="card">
          <h2>线索池 / Lead Board</h2>
          <div class="scroll-table">
            <table>
              <thead><tr><th>Lead</th><th>Category</th><th>Status</th><th>Priority</th><th>Matches</th></tr></thead>
              <tbody id="lead-table"></tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <h2>Group Matrix</h2>
          <div class="scroll-table">
            <table>
              <thead><tr><th>Group</th><th>Categories</th><th>Mode</th></tr></thead>
              <tbody id="group-table"></tbody>
            </table>
          </div>
        </div>
      </section>

      <section class="layout-2-bottom">
        <div class="card">
          <h3>Blacklist Hits</h3>
          <div id="blacklist-list" class="scroll-panel"></div>
        </div>
        <div class="card">
          <h3>Welcome Tasks</h3>
          <div id="welcome-list" class="scroll-panel"></div>
        </div>
      </section>

      <section class="card">
        <h3>Broadcast Records</h3>
        <div id="broadcast-list" class="scroll-panel"></div>
      </section>
    </main>

    <script>
      const api = {
        health: "/api/v1/health",
        leads: "/api/v1/leads",
        groups: "/api/v1/bot-ops/groups",
        overview: "/api/v1/bot-ops/overview",
        blacklist: "/api/v1/bot-ops/blacklist",
        welcome: "/api/v1/bot-ops/welcome-tasks",
        broadcasts: "/api/v1/bot-ops/broadcasts",
        scheduler: "/api/v1/bot-ops/scheduler/run-due",
        system: "/api/v1/system/config",
      };

      async function getJson(url) {
        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) throw new Error(url + " -> " + res.status);
        return res.json();
      }

      function option(label, value) {
        const el = document.createElement("option");
        el.textContent = label;
        el.value = value;
        return el;
      }

      const statusLabels = {
        pending_assignment: "Pending",
        manual_review: "Review",
        assigned: "Assigned",
        contacted: "Contacted",
        spec_confirmed: "Spec Confirmed",
        quoting: "Quoting",
        negotiating: "Negotiating",
        closed_won: "Won",
        closed_lost: "Lost",
        pending: "Pending",
        sent: "Sent",
        blocked: "Blocked",
        queued: "Queued",
        confirmed: "Confirmed",
        dismissed: "Dismissed",
      };

      const stageLabels = {
        welcome: "Welcome",
        nudge_5m: "5m Nudge",
        hot_leads_30m: "30m Follow-up",
        handoff_60m: "60m Handoff",
      };

      const healthLabels = { ok: "Healthy" };
      const gatewayLabels = {
        mock: "Mock",
        openclaw_live: "OpenClaw Live",
      };

      function renderRows(targetId, rows) {
        const target = document.getElementById(targetId);
        target.innerHTML = "";
        rows.forEach((row) => target.appendChild(row));
      }

      async function load() {
        const [health, leads, groups, overview, blacklist, welcome, broadcasts, system] = await Promise.all([
          getJson(api.health),
          getJson(api.leads),
          getJson(api.groups),
          getJson(api.overview),
          getJson(api.blacklist),
          getJson(api.welcome),
          getJson(api.broadcasts),
          getJson(api.system),
        ]);

        document.getElementById("health").textContent = healthLabels[health.status] || health.status;
        document.getElementById("stat-leads").textContent = leads.items.length;
        document.getElementById("stat-review").textContent = leads.items.filter((x) => x.status === "manual_review").length;
        document.getElementById("stat-blacklist").textContent = overview.pending_blacklist_hits;
        document.getElementById("stat-welcome").textContent = overview.pending_welcome_tasks;
        document.getElementById("stat-broadcasts").textContent = overview.sent_broadcasts;
        document.getElementById("gateway-mode").textContent = gatewayLabels[system.im_gateway_mode] || system.im_gateway_mode;
        document.getElementById("openclaw-enabled").textContent = system.openclaw_enabled ? "Enabled" : "Disabled";
        document.getElementById("openclaw-outbound").textContent = system.openclaw_outbound_enabled ? "Enabled" : "Disabled";

        const leadSelect = document.getElementById("lead-select");
        leadSelect.innerHTML = "";
        leads.items.forEach((item) => {
          leadSelect.appendChild(option(item.lead_id + " / " + item.summary, item.lead_id));
        });

        const groupSelect = document.getElementById("group-select");
        groupSelect.innerHTML = "";
        groups.items.filter((item) => item.allow_broadcast && !item.qa_only).forEach((item) => {
          groupSelect.appendChild(option(item.group_name, item.group_id));
        });

        renderRows("lead-table", leads.items.map((item) => {
          const tr = document.createElement("tr");
          tr.innerHTML = `<td>${item.lead_id}</td><td>${item.category_code}</td><td>${statusLabels[item.status] || item.status}</td><td>${item.priority}</td><td>${item.match_count}</td>`;
          return tr;
        }));

        renderRows("group-table", groups.items.map((item) => {
          const tr = document.createElement("tr");
          tr.innerHTML = `<td>${item.group_name}</td><td>${item.category_codes.join(", ")}</td><td>${item.qa_only ? "Q&A" : "Business"}</td>`;
          return tr;
        }));

        document.getElementById("blacklist-list").innerHTML = blacklist.items.map((item) =>
          `<div style="margin-bottom:12px"><span class="badge warn">${item.rule_code}</span><div class="muted">${item.source_message_id} / ${item.reason}</div><div class="muted">Status: ${statusLabels[item.status] || item.status}</div></div>`
        ).join("") || '<div class="muted">No blacklist hits</div>';

        document.getElementById("welcome-list").innerHTML = welcome.items.map((item) =>
          `<div style="margin-bottom:12px"><span class="badge ${item.status === "sent" ? "" : "warn"}">${stageLabels[item.stage] || item.stage}</span><div class="muted">${item.member_name} / ${statusLabels[item.status] || item.status}</div></div>`
        ).join("") || '<div class="muted">No welcome tasks</div>';

        document.getElementById("broadcast-list").innerHTML = broadcasts.items.map((item) =>
          `<div style="margin-bottom:16px"><div><span class="badge ${item.status === "blocked" ? "danger" : ""}">${statusLabels[item.status] || item.status}</span> <strong>${item.task_id}</strong></div><div class="muted">${item.lead_id} -> ${item.group_id}</div><pre>${item.markdown}</pre></div>`
        ).join("") || '<div class="muted">No broadcast records</div>';
      }

      document.getElementById("broadcast-btn").addEventListener("click", async () => {
        const leadId = document.getElementById("lead-select").value;
        const groupId = document.getElementById("group-select").value;
        if (!leadId || !groupId) return;
        await fetch(api.broadcasts, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lead_id: leadId, group_id: groupId }),
        });
        await load();
      });

      document.getElementById("scheduler-btn").addEventListener("click", async () => {
        await fetch(api.scheduler, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ run_at: new Date().toISOString() }),
        });
        await load();
      });

      load().catch((error) => {
        document.getElementById("health").textContent = "Load failed";
        document.body.insertAdjacentHTML("beforeend", `<div style="padding:16px;color:#b91c1c">Console failed to load: ${error.message}</div>`);
      });
    </script>
  </body>
</html>"""
