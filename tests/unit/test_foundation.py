from pathlib import Path

from infrastructure.configuration.loader import PROJECT_ROOT, load_settings
from infrastructure.monitoring.environment import collect_environment_report
from main import main


ROOT = Path(__file__).resolve().parents[2]


def test_project_layout_exists() -> None:
    expected = [
        "desktop",
        "core",
        "core/skills",
        "ai",
        "integrations/windows",
        "infrastructure/configuration",
        "config/settings.yaml",
        "docs/MASTER_SPEC.md",
        "docs/ROADMAP.md",
        "prompts/system_ptbr.md",
    ]
    missing = [item for item in expected if not (ROOT / item).exists()]
    assert missing == []


def test_settings_load_and_stay_offline() -> None:
    settings = load_settings()
    assert settings.app.name == "PIXEL"
    assert settings.app.offline_only is True
    assert settings.llm.base_url.startswith("http://127.0.0.1")
    assert settings.llm.max_loaded_models == 1
    assert settings.stt.local_files_only is True
    assert settings.stt.fallback_model == "small"
    assert settings.memory.db_path.endswith("pixel.db")


def test_models_directory_is_outside_repository() -> None:
    settings = load_settings()
    models_dir = Path(settings.app.models_dir).resolve()
    assert ROOT not in models_dir.parents and models_dir != ROOT


def test_environment_report_contains_real_checks() -> None:
    report = collect_environment_report()
    names = {check.name for check in report.checks}
    assert {"Python", "Sistema", "GPU NVIDIA", "Ollama", "Microfone"} <= names
    rendered = report.render()
    assert "PIXEL — diagnóstico de ambiente" in rendered


def test_cli_diagnose_runs() -> None:
    exit_code = main(["--diagnose"])
    assert exit_code in {0, 2}


def test_project_root_contains_runtime_files() -> None:
    assert (PROJECT_ROOT / "config" / "settings.yaml").exists()
    assert (PROJECT_ROOT / "prompts" / "system_ptbr.md").exists()
