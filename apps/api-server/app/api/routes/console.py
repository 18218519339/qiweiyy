from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["console"])


def _console_login_page() -> str:
    return """<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>后台登录 / Project Foundation Console</title>
    <style>
      :root {
        --bg: #f2f5fb;
        --panel: #ffffff;
        --text: #14213d;
        --muted: #5c677d;
        --line: #dbe2ea;
        --accent: #0f766e;
        --danger: #b91c1c;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
        font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
        background: radial-gradient(circle at top, #e9f7f5 0%, var(--bg) 52%, #eef2ff 100%);
        color: var(--text);
      }
      .panel {
        width: min(420px, calc(100vw - 32px));
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 20px;
        padding: 28px;
        box-shadow: 0 20px 45px rgba(15, 23, 42, 0.08);
      }
      h1 { margin: 0 0 12px; font-size: 26px; }
      p { margin: 0 0 20px; color: var(--muted); line-height: 1.6; }
      form { display: grid; gap: 14px; }
      label { font-size: 13px; color: var(--muted); }
      input {
        width: 100%;
        margin-top: 6px;
        border-radius: 12px;
        border: 1px solid var(--line);
        padding: 12px 14px;
        font-size: 15px;
      }
      button {
        border: 0;
        border-radius: 12px;
        padding: 12px 14px;
        font-size: 15px;
        font-weight: 700;
        background: var(--accent);
        color: #fff;
        cursor: pointer;
      }
      .error { min-height: 20px; color: var(--danger); font-size: 13px; }
    </style>
  </head>
  <body>
    <section class="panel">
      <h1>后台登录</h1>
      <p>请输入管理员账号和密码，进入 Project Foundation 控制台。</p>
      <form id="login-form">
        <label>账号<input id="username" name="username" autocomplete="username" required /></label>
        <label>密码<input id="password" name="password" type="password" autocomplete="current-password" required /></label>
        <div id="error" class="error"></div>
        <button type="submit">登录</button>
      </form>
    </section>
    <script>
      document.getElementById("login-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const errorNode = document.getElementById("error");
        errorNode.textContent = "";
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const response = await fetch("/api/v1/auth/login", {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        if (!response.ok) {
          errorNode.textContent = response.status === 401 ? "账号或密码错误。" : "登录失败，请稍后重试。";
          return;
        }
        window.location.replace("/console");
      });
    </script>
  </body>
</html>"""


def _console_shell() -> str:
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
        gap: 12px;
        flex-wrap: wrap;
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
        line-height: 1.6;
      }
      .toolbar {
        display: flex;
        gap: 10px;
        flex-wrap: wrap;
        margin-bottom: 12px;
      }
      .header-actions {
        display: flex;
        gap: 12px;
        align-items: center;
        flex-wrap: wrap;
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
      .stack {
        display: grid;
        gap: 8px;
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
      select, button, a.button {
        border-radius: 10px;
        border: 1px solid var(--line);
        padding: 10px 12px;
        font-size: 14px;
      }
      button, a.button {
        cursor: pointer;
        background: var(--accent);
        color: #fff;
        border-color: var(--accent);
        text-decoration: none;
      }
      button.secondary {
        background: #fff;
        color: var(--text);
      }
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
      <div class="header-actions">
        <div id="health" class="badge">加载中</div>
        <button id="logout-btn" class="secondary" type="button">退出登录</button>
      </div>
    </header>
    <main>
      <section class="grid">
        <div class="card"><div class="muted">线索总数</div><div class="stat" id="stat-leads">0</div></div>
        <div class="card"><div class="muted">待人工复核</div><div class="stat" id="stat-review">0</div></div>
        <div class="card"><div class="muted">待处理黑名单</div><div class="stat" id="stat-blacklist">0</div></div>
        <div class="card"><div class="muted">待执行客户欢迎</div><div class="stat" id="stat-welcome">0</div></div>
        <div class="card"><div class="muted">已发送播报</div><div class="stat" id="stat-broadcasts">0</div></div>
      </section>

      <section class="grid">
        <div class="card"><div class="muted">网关模式</div><div class="stat" id="gateway-mode">--</div></div>
        <div class="card"><div class="muted">企微直连</div><div class="stat" id="wecom-enabled">--</div></div>
        <div class="card"><div class="muted">客户私聊欢迎</div><div class="stat" id="wecom-customer-welcome">--</div></div>
        <div class="card"><div class="muted">需求播报群发</div><div class="stat" id="wecom-group-mass">--</div></div>
      </section>

      <section class="card">
        <h2>欢迎链路说明</h2>
        <div class="muted">
          当前欢迎链路已切换为“客户添加企业微信后立即私聊欢迎”。系统收到
          <code>change_external_contact/add_external_contact</code> 回调后，会直接调用企微欢迎语能力发送首条消息，
          并在消息中附带公开群导航页 <code>/directory/groups</code>。群内新人欢迎已停用，仅保留审计日志。
        </div>
      </section>

      <section class="card">
        <h2>需求播报操作</h2>
        <div class="toolbar">
          <select id="lead-select"></select>
          <select id="group-select"></select>
          <button id="broadcast-btn" type="button">发送 Markdown 播报</button>
          <button id="scheduler-btn" class="secondary" type="button">执行到期播报</button>
          <a id="directory-link" class="button" href="/directory/groups" target="_blank" rel="noreferrer">预览群导航页</a>
        </div>
        <div class="muted">
          播报调度仍然服务于需求群消息分发；客户欢迎不再依赖调度器，而是在企微回调内即时发送。
        </div>
      </section>

      <section class="layout-2">
        <div class="card">
          <h2>线索池</h2>
          <div class="scroll-table">
            <table>
              <thead><tr><th>线索</th><th>品类</th><th>状态</th><th>优先级</th><th>匹配数</th></tr></thead>
              <tbody id="lead-table"></tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <h2>群组矩阵</h2>
          <div class="scroll-table">
            <table>
              <thead><tr><th>群组</th><th>品类</th><th>模式</th></tr></thead>
              <tbody id="group-table"></tbody>
            </table>
          </div>
        </div>
      </section>

      <section class="layout-2-bottom">
        <div class="card">
          <h3>黑名单命中</h3>
          <div id="blacklist-list" class="scroll-panel"></div>
        </div>
        <div class="card">
          <h3>客户欢迎任务</h3>
          <div id="welcome-list" class="scroll-panel"></div>
        </div>
      </section>

      <section class="layout-2-bottom">
        <div class="card">
          <h3>群导航入口</h3>
          <div id="directory-list" class="scroll-panel"></div>
        </div>
        <div class="card">
          <h3>播报记录</h3>
          <div id="broadcast-list" class="scroll-panel"></div>
        </div>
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
        directory: "/api/v1/bot-ops/group-directory",
        broadcasts: "/api/v1/bot-ops/broadcasts",
        scheduler: "/api/v1/bot-ops/scheduler/run-due",
        system: "/api/v1/system/config",
      };

      async function getJson(url) {
        const res = await fetch(url, { cache: "no-store", credentials: "include" });
        if (res.status === 401) {
          window.location.reload();
          throw new Error("Authentication required");
        }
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
        failed: "执行失败",
        ignored: "已忽略",
        blocked: "已阻塞",
        queued: "排队中",
        confirmed: "已确认",
        dismissed: "已忽略",
      };

      const healthLabels = { ok: "运行正常" };
      const gatewayLabels = {
        mock: "Mock",
        openclaw_live: "OpenClaw Live",
        wecom_direct: "WeCom Direct",
      };

      function renderRows(targetId, rows) {
        const target = document.getElementById(targetId);
        target.innerHTML = "";
        rows.forEach((row) => target.appendChild(row));
      }

      function renderEmpty(message) {
        return `<div class="muted">${message}</div>`;
      }

      function welcomeStatusColor(status) {
        if (status === "failed") return "danger";
        if (status === "ignored") return "warn";
        return "";
      }

      async function load() {
        const [health, leads, groups, overview, blacklist, welcome, directory, broadcasts, system] = await Promise.all([
          getJson(api.health),
          getJson(api.leads),
          getJson(api.groups),
          getJson(api.overview),
          getJson(api.blacklist),
          getJson(api.welcome),
          getJson(api.directory),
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
        document.getElementById("wecom-enabled").textContent = system.wecom_enabled ? "已开启" : "已关闭";
        document.getElementById("wecom-customer-welcome").textContent = system.wecom_customer_welcome_enabled ? "已开启" : "已关闭";
        document.getElementById("wecom-group-mass").textContent = system.wecom_group_mass_enabled ? "已开启" : "已关闭";

        const leadSelect = document.getElementById("lead-select");
        leadSelect.innerHTML = "";
        leads.items.forEach((item) => {
          leadSelect.appendChild(option(item.lead_id + " / " + item.summary, item.lead_id));
        });

        const groupSelect = document.getElementById("group-select");
        groupSelect.innerHTML = "";
        groups.items
          .filter((item) => item.allow_broadcast && !item.qa_only)
          .forEach((item) => {
            groupSelect.appendChild(option(item.group_name, item.group_id));
          });

        renderRows(
          "lead-table",
          leads.items.map((item) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `<td>${item.lead_id}</td><td>${item.category_code}</td><td>${statusLabels[item.status] || item.status}</td><td>${item.priority}</td><td>${item.match_count}</td>`;
            return tr;
          }),
        );

        renderRows(
          "group-table",
          groups.items.map((item) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `<td>${item.group_name}</td><td>${item.category_codes.join(", ")}</td><td>${item.qa_only ? "问答" : "业务"}</td>`;
            return tr;
          }),
        );

        document.getElementById("blacklist-list").innerHTML =
          blacklist.items
            .map(
              (item) =>
                `<div class="stack" style="margin-bottom:12px"><span class="badge warn">${item.rule_code}</span><div class="muted">${item.source_message_id}</div><div class="muted">${item.reason}</div><div class="muted">状态：${statusLabels[item.status] || item.status}</div></div>`,
            )
            .join("") || renderEmpty("暂无黑名单命中");

        document.getElementById("welcome-list").innerHTML =
          welcome.items
            .map((item) => {
              const errorRow = item.last_error ? `<div class="muted" style="color:#b91c1c">失败原因：${item.last_error}</div>` : "";
              const sentRow = item.sent_at ? `<div class="muted">发送时间：${item.sent_at}</div>` : "";
              return `<div class="stack" style="margin-bottom:12px"><span class="badge ${welcomeStatusColor(item.status)}">客户欢迎</span><div class="muted">${item.external_user_name} / ${statusLabels[item.status] || item.status}</div><div class="muted">员工 ID：${item.staff_user_id}</div><div class="muted">客户 ID：${item.external_user_id}</div><div class="muted">导航页：${item.landing_page_url}</div><div class="muted">欢迎码：${item.welcome_code_present ? "已获取" : "缺失"}</div>${sentRow}${errorRow}</div>`;
            })
            .join("") || renderEmpty("暂无客户欢迎任务");

        document.getElementById("directory-list").innerHTML =
          directory.items
            .map(
              (item) =>
                `<div class="stack" style="margin-bottom:12px"><div><span class="badge">${item.segment}端</span> <strong>${item.group_name}</strong></div><div class="muted">${item.category_label} / 排序 ${item.sort_order}</div><div class="muted">${item.is_enabled ? "已启用" : "已停用"}</div><div class="muted">${item.qr_code_url}</div></div>`,
            )
            .join("") || renderEmpty("暂无群导航入口");

        document.getElementById("broadcast-list").innerHTML =
          broadcasts.items
            .map(
              (item) =>
                `<div style="margin-bottom:16px"><div><span class="badge ${item.status === "blocked" ? "danger" : ""}">${statusLabels[item.status] || item.status}</span> <strong>${item.task_id}</strong></div><div class="muted">${item.lead_id} -> ${item.group_id}</div><pre>${item.markdown}</pre></div>`,
            )
            .join("") || renderEmpty("暂无播报记录");
      }

      document.getElementById("broadcast-btn").addEventListener("click", async () => {
        const leadId = document.getElementById("lead-select").value;
        const groupId = document.getElementById("group-select").value;
        if (!leadId || !groupId) return;
        await fetch(api.broadcasts, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lead_id: leadId, group_id: groupId }),
        });
        await load();
      });

      document.getElementById("scheduler-btn").addEventListener("click", async () => {
        await fetch(api.scheduler, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ run_at: new Date().toISOString() }),
        });
        await load();
      });

      document.getElementById("logout-btn").addEventListener("click", async () => {
        await fetch("/api/v1/auth/logout", {
          method: "POST",
          credentials: "include",
        });
        window.location.reload();
      });

      load().catch((error) => {
        document.getElementById("health").textContent = "加载失败";
        document.body.insertAdjacentHTML("beforeend", `<div style="padding:16px;color:#b91c1c">控制台加载失败：${error.message}</div>`);
      });
    </script>
  </body>
</html>"""


@router.get("/console", response_class=HTMLResponse)
def zero_build_console(request: Request) -> str:
    identity = request.app.state.admin_session_manager.read_identity(request)
    if identity is None:
        return _console_login_page()
    return _console_shell()
