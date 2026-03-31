from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "scripts"
DOCS_DIR = ROOT / "docs"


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
