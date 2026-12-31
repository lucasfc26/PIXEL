import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from desktop.diagnostics.panel import DiagnosticsPanel
from desktop.hotkeys import parse_hotkey
from desktop.overlay.window import OverlayWindow
from desktop.settings.dialog import SettingsDialog
from desktop.startup import startup_command
from desktop.theme import STATE_LABELS
from desktop.windows.panel import ExpandedPanel
from infrastructure.configuration.loader import load_settings


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance() or QApplication([])
    return app


def test_desktop_settings_include_overlay_fields() -> None:
    settings = load_settings()
    assert settings.desktop.overlay_size >= 112
    assert settings.desktop.hotkey
    assert settings.stt.beam_size >= 1
    assert settings.vad.barge_in_chunks >= 2


def test_parse_hotkey_ctrl_shift_space() -> None:
    modifiers, vk = parse_hotkey("Ctrl+Shift+Space")
    assert modifiers == 0x0002 | 0x0004
    assert vk == 0x20


def test_overlay_states_and_panel(qapp: QApplication) -> None:
    overlay = OverlayWindow(size=168)
    overlay.set_state("listening")
    assert overlay.status.text() == STATE_LABELS["listening"]
    overlay.set_state("speaking")
    assert overlay.orb.state == "speaking"
    overlay.set_overlay_size(200)
    assert overlay.width() == 200
    overlay.set_microphone_enabled(False)
    assert overlay.mic_btn.text() == "Mudo"
    overlay.set_microphone_enabled(True)
    assert overlay.mic_btn.text() == "Mic"

    panel = ExpandedPanel()
    panel.set_user_text("Olá, PIXEL")
    panel.set_assistant_text("Olá. Como posso ajudar?")
    panel.set_microphone_enabled(False)
    panel.show_memories([(1, "O usuário usa Windows 11")])
    assert "Olá, PIXEL" in panel.user_label.text()
    assert "ajudar" in panel.reply_view.toPlainText() or panel.memory_list.count() == 1
    assert panel.mic_btn.text() == "Microfone mudo"
    assert panel.memory_list.item(0).text() == "O usuário usa Windows 11"
    overlay.close()
    panel.close()


def test_settings_dialog_and_diagnostics(qapp: QApplication) -> None:
    settings = load_settings()
    dialog = SettingsDialog(settings)
    diagnostics = DiagnosticsPanel(settings)
    diagnostics.refresh()
    assert dialog.start_with_windows.text()
    assert "RAM:" in diagnostics.body.text()
    assert "main.py" in startup_command()
    dialog.close()
    diagnostics.close()


def test_diagnostics_only_measures_while_visible(qapp: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    import threading
    import time

    from desktop.diagnostics import panel as module

    threads: list[str] = []

    def fake_status() -> dict[str, object]:
        threads.append(threading.current_thread().name)
        return {"cpu_percent": 7}

    monkeypatch.setattr(module, "system_status", fake_status)
    panel = DiagnosticsPanel(load_settings())
    panel.refresh()
    panel.set_metrics(stt_seconds=0.2)
    assert threads == []
    assert not panel._timer.isActive()

    panel.show()
    deadline = time.time() + 3
    while "CPU: 7%" not in panel.body.text() and time.time() < deadline:
        qapp.processEvents()
    assert "CPU: 7%" in panel.body.text()
    assert threads[0] != threading.main_thread().name

    panel.hide()
    assert not panel._timer.isActive()


def test_external_programs_never_open_a_console(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    from infrastructure.monitoring import resources

    flags: list[int] = []

    def fake_run(*_args: object, **kwargs: object) -> subprocess.CompletedProcess:
        flags.append(int(kwargs.get("creationflags", 0)))
        return subprocess.CompletedProcess([], 0, stdout="RTX, 8151, 5000, 3000, 12, 45\n", stderr="")

    monkeypatch.setattr(resources.shutil, "which", lambda _name: "nvidia-smi")
    monkeypatch.setattr(resources.subprocess, "run", fake_run)
    snapshot = resources.capture_resources()
    assert flags == [subprocess.CREATE_NO_WINDOW]
    assert (snapshot.vram_used_mb, snapshot.gpu_temperature_c) == (5000, 45)
