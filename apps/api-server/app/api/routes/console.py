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
    <title>项目基础零构建控制台</title>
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
      }
    </style>
  </head>
  <body>
    <header>
      <h1>项目基础零构建控制台</h1>
      <div id="health" class="badge">加载中</div>
    </header>
    <main>
      <section class="grid">
        <div class="card"><div class="muted">线索总数</div><div class="stat" id="stat-leads">0</div></div>
        <div class="card"><div class="muted">待人工复核</div><div class="stat" id="stat-review">0</div></div>
        <div class="card"><div class="muted">待审黑名单</div><div class="stat" id="stat-blacklist">0</div></div>
        <div class="card"><div class="muted">待执行欢迎任务</div><div class="stat" id="stat-welcome">0</div></div>
        <div class="card"><div class="muted">已发送播报</div><div class="stat" id="stat-broadcasts">0</div></div>
      </section>

      <section class="grid">
        <div class="card"><div class="muted">网关模式</div><div class="stat" id="gateway-mode">--</div></div>
        <div class="card"><div class="muted">OpenClaw 接入</div><div class="stat" id="openclaw-enabled">--</div></div>
        <div class="card"><div class="muted">OpenClaw 出站</div><div class="stat" id="openclaw-outbound">--</div></div>
      </section>

      <section class="card">
        <h2>播报操作</h2>
        <div class="toolbar">
          <select id="lead-select"></select>
          <select id="group-select"></select>
          <button id="broadcast-btn">发送 Markdown 播报</button>
          <button id="scheduler-btn" class="secondary">执行到期任务</button>
        </div>
        <div class="muted">该页面直接调用 /api/v1/leads、/api/v1/bot-ops/overview 和 /api/v1/system/config，无需依赖 Vite 构建。</div>
      </section>

      <section class="layout-2">
        <div class="card">
          <h2>线索池</h2>
          <table>
            <thead><tr><th>线索编号</th><th>品类</th><th>状态</th><th>优先级</th><th>匹配数</th></tr></thead>
            <tbody id="lead-table"></tbody>
          </table>
        </div>
        <div class="card">
          <h2>群组矩阵</h2>
          <table>
            <thead><tr><th>群组</th><th>品类</th><th>模式</th></tr></thead>
            <tbody id="group-table"></tbody>
          </table>
        </div>
      </section>

      <section class="layout-2-bottom">
        <div class="card">
          <h3>黑名单命中</h3>
          <div id="blacklist-list"></div>
        </div>
        <div class="card">
          <h3>欢迎任务</h3>
          <div id="welcome-list"></div>
        </div>
      </section>

      <section class="card">
        <h3>播报记录</h3>
        <div id="broadcast-list"></div>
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
        const res = await fetch(url);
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
        pending_assignment: "待分配",
        manual_review: "待复核",
        assigned: "已分配",
        contacted: "已联系",
        spec_confirmed: "规格已确认",
        quoting: "报价中",
        negotiating: "谈判中",
        closed_won: "已成交",
        closed_lost: "已流失",
        pending: "待执行",
        sent: "已发送",
        blocked: "已阻断",
        queued: "排队中",
        confirmed: "已确认",
        dismissed: "已忽略",
      };

      const stageLabels = {
        welcome: "入群欢迎",
        nudge_5m: "5分钟提醒",
        hot_leads_30m: "30分钟热门需求",
        handoff_60m: "60分钟人工接管",
      };

      const healthLabels = { ok: "运行正常" };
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
        document.getElementById("openclaw-enabled").textContent = system.openclaw_enabled ? "已开启" : "未开启";
        document.getElementById("openclaw-outbound").textContent = system.openclaw_outbound_enabled ? "已开启" : "未开启";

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
          tr.innerHTML = `<td>${item.group_name}</td><td>${item.category_codes.join(", ")}</td><td>${item.qa_only ? "问答模式" : "业务模式"}</td>`;
          return tr;
        }));

        document.getElementById("blacklist-list").innerHTML = blacklist.items.map((item) =>
          `<div style="margin-bottom:12px"><span class="badge warn">${item.rule_code}</span><div class="muted">${item.source_message_id} / ${item.reason}</div><div class="muted">状态：${statusLabels[item.status] || item.status}</div></div>`
        ).join("") || '<div class="muted">暂无黑名单命中</div>';

        document.getElementById("welcome-list").innerHTML = welcome.items.map((item) =>
          `<div style="margin-bottom:12px"><span class="badge ${item.status === "sent" ? "" : "warn"}">${stageLabels[item.stage] || item.stage}</span><div class="muted">${item.member_name} / ${statusLabels[item.status] || item.status}</div></div>`
        ).join("") || '<div class="muted">暂无欢迎任务</div>';

        document.getElementById("broadcast-list").innerHTML = broadcasts.items.map((item) =>
          `<div style="margin-bottom:16px"><div><span class="badge ${item.status === "blocked" ? "danger" : ""}">${statusLabels[item.status] || item.status}</span> <strong>${item.task_id}</strong></div><div class="muted">${item.lead_id} -> ${item.group_id}</div><pre>${item.markdown}</pre></div>`
        ).join("") || '<div class="muted">暂无播报记录</div>';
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
        document.getElementById("health").textContent = "加载失败";
        document.body.insertAdjacentHTML("beforeend", `<div style="padding:16px;color:#b91c1c">控制台加载失败：${error.message}</div>`);
      });
    </script>
  </body>
</html>"""
