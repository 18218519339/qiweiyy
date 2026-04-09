from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "scripts"
DOCS_DIR = ROOT / "docs"
ADMIN_WEB_DIR = ROOT / "apps" / "admin-web" / "src"


def test_cmd_startup_scripts_exist() -> None:
    assert (SCRIPTS_DIR / "doctor.cmd").exists()
    assert (SCRIPTS_DIR / "doctor.ps1").exists()
    assert (SCRIPTS_DIR / "start-api.cmd").exists()
    assert (SCRIPTS_DIR / "start-admin.cmd").exists()
    assert (SCRIPTS_DIR / "start-infra.cmd").exists()
    assert (SCRIPTS_DIR / "start-all.cmd").exists()


def test_powershell_wrappers_delegate_to_cmd() -> None:
    api_script = (SCRIPTS_DIR / "start-api.ps1").read_text(encoding="utf-8")
    admin_script = (SCRIPTS_DIR / "start-admin.ps1").read_text(encoding="utf-8")

    assert "cmd.exe" in api_script
    assert "start-api.cmd" in api_script
    assert "uvicorn app.main:app --reload" not in api_script

    assert "cmd.exe" in admin_script
    assert "start-admin.cmd" in admin_script
    assert "npm run dev" not in admin_script


def test_docs_call_out_cmd_based_startup() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    dev_setup = (DOCS_DIR / "dev-setup.md").read_text(encoding="utf-8")

    assert "cmd" in readme.lower()
    assert "npm.cmd" in readme
    assert "doctor.cmd" in readme
    assert "/api/v1/health" in readme
    assert "cmd" in dev_setup.lower()
    assert "npm.cmd" in dev_setup
    assert "doctor.cmd" in dev_setup
    assert "/api/v1/health" in dev_setup


def test_cmd_startup_scripts_run_doctor_first() -> None:
    api_script = (SCRIPTS_DIR / "start-api.cmd").read_text(encoding="utf-8")
    admin_script = (SCRIPTS_DIR / "start-admin.cmd").read_text(encoding="utf-8")
    infra_script = (SCRIPTS_DIR / "start-infra.cmd").read_text(encoding="utf-8")
    all_script = (SCRIPTS_DIR / "start-all.cmd").read_text(encoding="utf-8")

    assert 'doctor.cmd" api' in api_script
    assert 'doctor.cmd" admin' in admin_script
    assert 'doctor.cmd" infra' in infra_script
    assert 'doctor.cmd" all' in all_script


def test_doctor_scripts_cover_windows_preflight_checks() -> None:
    doctor_cmd = (SCRIPTS_DIR / "doctor.cmd").read_text(encoding="utf-8")
    doctor_ps1 = (SCRIPTS_DIR / "doctor.ps1").read_text(encoding="utf-8")

    assert "python" in doctor_cmd.lower()
    assert "node" in doctor_cmd.lower()
    assert "npm.cmd" in doctor_cmd
    assert "docker" in doctor_cmd.lower()
    assert "5432" in doctor_cmd
    assert "6379" in doctor_cmd
    assert "8000" in doctor_cmd
    assert "5173" in doctor_cmd
    assert "esbuild" in doctor_cmd.lower()
    assert "PATH" in doctor_ps1
    assert "Path" in doctor_ps1


def test_smoke_test_script_covers_mock_mvp_workflow() -> None:
    smoke_test = (SCRIPTS_DIR / "smoke-test.ps1").read_text(encoding="utf-8")

    assert "system/config" in smoke_test
    assert "webhooks/messages" in smoke_test
    assert "webhooks/member-events" in smoke_test
    assert "bot-ops/broadcasts" in smoke_test
    assert "bot-ops/scheduler/run-due" in smoke_test
    assert "/events" in smoke_test
    assert "bot-ops/blacklist" in smoke_test
    assert "bot-ops/welcome-tasks" in smoke_test
    assert "manual_review" in smoke_test
    assert "pending_assignment" in smoke_test


def test_admin_dashboard_reads_system_config_and_renders_recent_events() -> None:
    api_client = (ADMIN_WEB_DIR / "lib" / "api.ts").read_text(encoding="utf-8")
    dashboard = (ADMIN_WEB_DIR / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")

    assert "fetchSystemConfig" in api_client
    assert "/system/config" in api_client
    assert "systemConfig" in dashboard
    assert "fetchSystemConfig" in dashboard
    assert "recentEvents" in dashboard
    assert "created_at" in dashboard
    assert ".sort(" in dashboard


def test_admin_dashboard_and_workbenches_define_scrollable_panels() -> None:
    dashboard = (ADMIN_WEB_DIR / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    bot_ops = (ADMIN_WEB_DIR / "components" / "BotOpsWorkbench.tsx").read_text(encoding="utf-8")
    review = (ADMIN_WEB_DIR / "components" / "ReviewWorkbench.tsx").read_text(encoding="utf-8")
    match = (ADMIN_WEB_DIR / "components" / "MatchWorkbench.tsx").read_text(encoding="utf-8")
    lead_board = (ADMIN_WEB_DIR / "components" / "LeadBoard.tsx").read_text(encoding="utf-8")

    assert "overflowY" in dashboard
    assert "maxHeight" in dashboard
    assert "overflowY" in bot_ops
    assert "maxHeight" in bot_ops
    assert "scroll={{ y:" in review
    assert "overflowY" in match
    assert "scroll={{ y:" in lead_board


def test_admin_dashboard_primary_labels_are_chinese() -> None:
    dashboard = (ADMIN_WEB_DIR / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")

    assert "线索与机器人运营控制台" in dashboard
    assert "最近事件" in dashboard
    assert 'label: "线索池"' in dashboard
    assert 'label: "人工复核"' in dashboard
    assert 'label: "匹配工作台"' in dashboard
    assert 'label: "机器人运营台"' in dashboard


def test_console_route_contains_scrollable_panel_styles() -> None:
    console_route = (ROOT / "apps" / "api-server" / "app" / "api" / "routes" / "console.py").read_text(encoding="utf-8")

    assert ".scroll-panel" in console_route
    assert ".scroll-table" in console_route
    assert "overflow-y: auto" in console_route
    assert "max-height" in console_route


def test_admin_api_client_supports_demo_api_override_and_local_fallback() -> None:
    api_client = (ADMIN_WEB_DIR / "lib" / "api.ts").read_text(encoding="utf-8")

    assert "apiBase" in api_client
    assert "URLSearchParams" in api_client
    assert "8004/api/v1" in api_client
    assert "health" in api_client


def test_demo_scripts_exist_for_individual_mvp_flows() -> None:
    expected = [
        "demo-lib.ps1",
        "demo-faq.ps1",
        "demo-create-lead.ps1",
        "demo-manual-review.ps1",
        "demo-blacklist-hit.ps1",
        "demo-welcome-tasks.ps1",
        "demo-broadcast.ps1",
        "demo-mvp-all.ps1",
    ]

    for name in expected:
        assert (SCRIPTS_DIR / name).exists(), name


def test_individual_demo_scripts_share_demo_library() -> None:
    for name in [
        "demo-faq.ps1",
        "demo-create-lead.ps1",
        "demo-manual-review.ps1",
        "demo-blacklist-hit.ps1",
        "demo-welcome-tasks.ps1",
        "demo-broadcast.ps1",
    ]:
        content = (SCRIPTS_DIR / name).read_text(encoding="utf-8")
        assert "demo-lib.ps1" in content

    demo_all = (SCRIPTS_DIR / "demo-mvp-all.ps1").read_text(encoding="utf-8")
    assert "demo-faq.ps1" in demo_all
    assert "demo-create-lead.ps1" in demo_all
    assert "demo-manual-review.ps1" in demo_all
    assert "demo-blacklist-hit.ps1" in demo_all
    assert "demo-welcome-tasks.ps1" in demo_all
    assert "demo-broadcast.ps1" in demo_all


def test_wecom_runbook_and_checklist_cover_customer_welcome_flow() -> None:
    runbook = (DOCS_DIR / "wecom-direct-runbook.md").read_text(encoding="utf-8")
    checklist = (DOCS_DIR / "wecom-direct-checklist.md").read_text(encoding="utf-8")

    assert "私聊欢迎" in runbook
    assert "add_external_contact" in runbook
    assert "send_welcome_msg" in runbook
    assert "directory/groups" in runbook

    assert "私聊欢迎" in checklist
    assert "welcome_code" in checklist
    assert "directory/groups" in checklist


def test_display_labels_cover_customer_welcome_states() -> None:
    display = (ADMIN_WEB_DIR / "lib" / "display.ts").read_text(encoding="utf-8")
    bot_ops = (ADMIN_WEB_DIR / "components" / "BotOpsWorkbench.tsx").read_text(encoding="utf-8")
    console_route = (ROOT / "apps" / "api-server" / "app" / "api" / "routes" / "console.py").read_text(encoding="utf-8")

    assert 'sent: "已发送"' in display
    assert 'failed: "执行失败"' in display
    assert "landing_page_url" in bot_ops
    assert "welcome_code_present" in bot_ops
    assert "last_error" in bot_ops
    assert "客户欢迎" in console_route
