"""PIXEL desktop application: overlay, panel, tray and settings."""

from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from ai.audio.devices import device_preference
from core.assistant.service import AssistantService
from desktop.diagnostics.panel import DiagnosticsPanel
from desktop.hotkeys import GlobalHotkey
from desktop.overlay.window import OverlayWindow
from desktop.position import desktop_settings, migrate_preferences, restore_position, save_position
from desktop.runtime import VoiceRuntime
from desktop.settings.dialog import SettingsDialog
from desktop.startup import set_startup_enabled
from desktop.theme import STATE_LABELS
from desktop.tray.icon import TrayController
from desktop.windows.panel import ExpandedPanel
from infrastructure.configuration.loader import PixelSettings


class PixelDesktop:
    def __init__(self, settings: PixelSettings, assistant: AssistantService) -> None:
        self.settings = settings
        self.assistant = assistant
        stored = desktop_settings()
        size = int(stored.value("overlay/size", settings.desktop.overlay_size))
        self.overlay = OverlayWindow(size=size)
        self.panel = ExpandedPanel()
        self.diagnostics = DiagnosticsPanel(settings)
        self.tray = TrayController()
        self.runtime = VoiceRuntime(settings, assistant)
        self.hotkey = GlobalHotkey(settings.desktop.hotkey)
        self._history: list[str] = []
        self._error_timer = QTimer()
        self._error_timer.setSingleShot(True)
        self._error_timer.timeout.connect(lambda: self._set_state("idle"))
        self._apply_stored_preferences()
        self._connect()

    def start(self) -> None:
        restore_position(self.overlay)
        if self.settings.desktop.start_minimized:
            self.overlay.hide()
        else:
            self.overlay.show()
        self.tray.show()
        hwnd = int(self.overlay.winId())
        if self.hotkey.register(hwnd):
            QApplication.instance().installNativeEventFilter(self.hotkey)
        self.runtime.event.connect(self._on_voice_event)
        self.runtime.start()

    def shutdown(self) -> None:
        save_position(self.overlay)
        self.runtime.stop()
        self.hotkey.unregister(int(self.overlay.winId()))
        self.tray.hide()

    def _connect(self) -> None:
        self.overlay.clicked.connect(self.toggle_panel)
        self.overlay.moved.connect(lambda: save_position(self.overlay))
        self.overlay.resized.connect(self._on_resized)
        self.overlay.microphone_toggled.connect(self._set_microphone_enabled)
        self.panel.interrupt_requested.connect(self.runtime.interrupt)
        self.panel.microphone_toggled.connect(self._set_microphone_enabled)
        self.panel.history_requested.connect(self._show_history)
        self.panel.memories_requested.connect(self._show_memories)
        self.panel.memory_delete_requested.connect(self._delete_memory)
        self.panel.settings_requested.connect(self.open_settings)
        self.panel.diagnostics_requested.connect(self.open_diagnostics)
        self.tray.show_requested.connect(self._show_overlay)
        self.tray.expand_requested.connect(self._show_panel)
        self.tray.settings_requested.connect(self.open_settings)
        self.tray.diagnostics_requested.connect(self.open_diagnostics)
        self.tray.quit_requested.connect(QApplication.instance().quit)
        self.hotkey.activated.connect(self.toggle_panel)

    def _apply_stored_preferences(self) -> None:
        stored = desktop_settings()
        migrate_preferences(stored)
        opacity = float(stored.value("desktop/opacity", self.settings.desktop.opacity))
        always_on_top = stored.value("desktop/always_on_top", self.settings.desktop.always_on_top, bool)
        animations = stored.value("desktop/animations", self.settings.desktop.animations, bool)
        volume = float(stored.value("audio/volume", self.settings.tts.volume))
        input_device = stored.value("audio/input_device", self.settings.audio.input_device)
        output_device = stored.value("audio/output_device", self.settings.audio.output_device)
        self.overlay.setWindowOpacity(opacity)
        self.panel.setWindowOpacity(min(1.0, opacity + 0.04))
        self.overlay.orb.set_animations_enabled(bool(animations))
        self.settings.tts.volume = volume
        self.settings.audio.input_device = device_preference(input_device)
        self.settings.audio.output_device = device_preference(output_device)
        start_minimized = stored.value("desktop/start_minimized", self.settings.desktop.start_minimized, bool)
        self.settings.desktop.start_minimized = bool(start_minimized)
        self.settings.tts.length_scale = float(stored.value("tts/length_scale", self.settings.tts.length_scale))
        self.settings.vad.threshold = float(stored.value("vad/threshold", self.settings.vad.threshold))
        self.settings.vad.end_silence_ms = int(stored.value("vad/end_silence_ms", self.settings.vad.end_silence_ms))
        self.settings.vad.barge_in_enabled = stored.value("vad/barge_in", True, bool)
        self.settings.llm.temperature = float(stored.value("llm/temperature", self.settings.llm.temperature))
        self.settings.memory.extract_facts = stored.value("memory/extract_facts", self.settings.memory.extract_facts, bool)
        self.assistant.tools_enabled = stored.value("tools/enabled", True, bool)
        stored_voice = stored.value("tts/voice", self.settings.tts.voice)
        voice_control = getattr(self.assistant, "voice_control", None)
        if voice_control is not None:
            voice_control.bind_follow_windows(lambda key: desktop_settings().remove(f"audio/{key}"))
            voice_control.bind_persist(lambda voice_id: desktop_settings().setValue("tts/voice", voice_id))
            if stored_voice:
                try:
                    voice_control.set_voice(str(stored_voice))
                except FileNotFoundError:
                    pass
        if self.assistant.memory is not None:
            self.assistant.memory.settings.extract_facts = self.settings.memory.extract_facts
        if not always_on_top:
            self.overlay.apply_flags(False)

    def _set_microphone_enabled(self, enabled: bool) -> None:
        self.runtime.set_microphone_enabled(enabled)
        self.panel.set_microphone_enabled(enabled)
        self.overlay.set_microphone_enabled(enabled)
        self.diagnostics.set_microphone_enabled(enabled)
        if enabled:
            self._set_state("idle")
        else:
            self._set_state("idle", "Microfone mudo")

    def toggle_panel(self) -> None:
        if self.panel.isVisible():
            self.panel.hide()
        else:
            self._show_panel()

    def open_diagnostics(self) -> None:
        self.diagnostics.refresh()
        self.diagnostics.show()
        self.diagnostics.raise_()

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self.panel if self.panel.isVisible() else self.overlay)
        dialog.applied.connect(self._apply_settings)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        dialog.exec()

    def _apply_settings(self, payload: dict) -> None:
        previous_input = self.settings.audio.input_device
        previous_output = self.settings.audio.output_device
        self.overlay.setWindowOpacity(float(payload["opacity"]))
        self.panel.setWindowOpacity(min(1.0, float(payload["opacity"]) + 0.04))
        self.overlay.set_overlay_size(int(payload["overlay_size"]))
        self.overlay.orb.set_animations_enabled(bool(payload["animations"]))
        self.overlay.apply_flags(bool(payload["always_on_top"]))
        self.runtime.set_volume(float(payload["volume"]))
        self.runtime.apply_voice_settings(payload)
        self.settings.audio.input_device = payload["input_device"]
        self.settings.audio.output_device = payload["output_device"]
        self.settings.desktop.start_minimized = bool(payload["start_minimized"])
        self.settings.llm.temperature = float(payload["temperature"])
        self.settings.memory.extract_facts = bool(payload["extract_facts"])
        self.assistant.tools_enabled = bool(payload["tools_enabled"])
        voice_control = getattr(self.assistant, "voice_control", None)
        if voice_control is not None and payload.get("tts_voice"):
            voice_control.set_voice(str(payload["tts_voice"]))
        if self.assistant.memory is not None:
            self.assistant.memory.settings.extract_facts = self.settings.memory.extract_facts
        set_startup_enabled(bool(payload["start_with_windows"]))
        restore_position(self.overlay)
        self.overlay.show()
        self.hotkey.unregister(int(self.overlay.winId()))
        if self.hotkey.register(int(self.overlay.winId())):
            QApplication.instance().installNativeEventFilter(self.hotkey)
        if previous_input != payload["input_device"] or previous_output != payload["output_device"]:
            self.runtime.start()

    def _on_resized(self, size: int) -> None:
        stored = desktop_settings()
        stored.setValue("overlay/size", size)
        save_position(self.overlay)

    def _show_overlay(self) -> None:
        self.overlay.show()
        self.overlay.raise_()

    def _show_panel(self) -> None:
        geo = self.overlay.frameGeometry()
        screen = self.overlay.screen() or QGuiApplication.primaryScreen()
        area = screen.availableGeometry() if screen is not None else geo
        width = self.panel.width()
        height = self.panel.height()
        x = geo.left() - width - 16
        if x < area.left():
            x = geo.right() + 16
        if x + width > area.right():
            x = max(area.left() + 8, area.right() - width - 8)
        y = geo.center().y() - height // 2
        y = min(max(y, area.top() + 8), area.bottom() - height - 8)
        self.panel.move(x, y)
        self.panel.show()
        self.panel.raise_()

    def _show_history(self) -> None:
        lines: list[str] = []
        if self.assistant.memory is not None:
            for role, content in self.assistant.memory.recent_history():
                speaker = "Você" if role == "user" else self.assistant.personality.name
                lines.append(f"{speaker}: {content}")
        if not lines:
            for message in self.assistant.session.messages:
                speaker = "Você" if message.role == "user" else self.assistant.personality.name
                lines.append(f"{speaker}: {message.content}")
        self.panel.append_history(lines)
        self._show_panel()

    def _show_memories(self) -> None:
        items: list[tuple[int, str]] = []
        if self.assistant.memory is not None:
            items = [(record.id, record.content) for record in self.assistant.memory.list_memories()]
        self.panel.show_memories(items)
        self._show_panel()

    def _delete_memory(self, memory_id: int) -> None:
        if self.assistant.memory is not None:
            self.assistant.memory.delete_memory(memory_id)
        self._show_memories()

    def _on_voice_event(self, kind: str, payload: object) -> None:
        data = payload if isinstance(payload, dict) else {}
        if kind == "state":
            self._set_state(str(data.get("state", "idle")), data.get("message"))
        elif kind == "level":
            rms = float(data.get("rms", 0.0))
            self.overlay.set_level(rms)
            self.panel.set_level(rms)
        elif kind == "user":
            text = str(data.get("text", ""))
            self.panel.set_user_text(text)
            self._history.append(f"Você: {text}")
        elif kind == "assistant_delta":
            self.panel.set_assistant_text(str(data.get("text", "")))
            self.panel.reply_view.show()
        elif kind == "assistant_done":
            text = str(data.get("text", "")).strip()
            if text:
                self.panel.set_assistant_text(text)
                self._history.append(f"{self.assistant.personality.name}: {text}")
        elif kind == "interrupted":
            self._set_state("listening", "Pode falar")
        elif kind == "error":
            self._set_state("error", str(data.get("message", "Falha temporária")))
            self._error_timer.start(3200)
        elif kind == "ready":
            microphone = str(data.get("microphone", "microfone padrão"))
            self.overlay.hint.setText(microphone.split("(")[0].strip()[:22] or "PIXEL")
            self._set_state("idle")
        elif kind == "metrics":
            self.diagnostics.set_metrics(
                stt_seconds=data.get("stt_seconds"),
                llm_seconds=data.get("llm_seconds"),
            )
        elif kind == "mic":
            enabled = bool(data.get("enabled", True))
            self.panel.set_microphone_enabled(enabled)
            self.overlay.set_microphone_enabled(enabled)
            if not enabled:
                self._set_state("idle", "Microfone mudo")

    def _set_state(self, state: str, message: str | None = None) -> None:
        label = message or STATE_LABELS.get(state, state)
        self.overlay.set_state(state, label)
        self.panel.set_state(label)


def run_desktop(settings: PixelSettings, assistant: AssistantService) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    desktop = PixelDesktop(settings, assistant)
    app.aboutToQuit.connect(desktop.shutdown)
    desktop.start()
    return app.exec()
