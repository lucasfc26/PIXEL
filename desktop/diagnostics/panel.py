"""Live diagnostics panel for RAM, GPU, models and latency."""

from __future__ import annotations

from threading import Thread

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from desktop.theme import BORDER, CYAN, MUTED, PANEL, SOFT_WHITE
from infrastructure.configuration.loader import PixelSettings
from integrations.windows.system.monitor import system_status


class DiagnosticsPanel(QWidget):
    status_ready = Signal(object)

    def __init__(self, settings: PixelSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.last_stt_seconds: float | None = None
        self.last_llm_seconds: float | None = None
        self.microphone_enabled = True
        self.setWindowTitle("Diagnóstico do PIXEL")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(420, 360)
        root = QVBoxLayout(self)
        card = QWidget(self)
        card.setObjectName("card")
        card.setStyleSheet(
            f"""
            QWidget#card {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 18px;
            }}
            QLabel {{ color: {SOFT_WHITE}; background: transparent; }}
            QPushButton {{
                background: rgba(47, 123, 255, 40);
                color: {SOFT_WHITE};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 6px 10px;
            }}
            """
        )
        layout = QVBoxLayout(card)
        title = QLabel("Diagnóstico")
        title.setStyleSheet(f"color: {CYAN}; font-size: 16px; font-weight: 600;")
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setStyleSheet(f"color: {MUTED};")
        close_btn = QPushButton("Fechar")
        close_btn.clicked.connect(self.hide)
        layout.addWidget(title)
        layout.addWidget(self.body, 1)
        layout.addWidget(close_btn)
        root.addWidget(card)
        self._timer = QTimer(self)
        self._timer.setInterval(1500)
        self._timer.timeout.connect(self.refresh)
        self._status: dict[str, object] = {}
        self._measuring = False
        self.status_ready.connect(self._show_status)
        self._render()

    def showEvent(self, event) -> None:  # noqa: ANN001, N802
        super().showEvent(event)
        self._timer.start()
        self.refresh()

    def hideEvent(self, event) -> None:  # noqa: ANN001, N802
        self._timer.stop()
        super().hideEvent(event)

    def set_metrics(self, stt_seconds: float | None = None, llm_seconds: float | None = None) -> None:
        if stt_seconds is not None:
            self.last_stt_seconds = stt_seconds
        if llm_seconds is not None:
            self.last_llm_seconds = llm_seconds
        self._render()

    def set_microphone_enabled(self, enabled: bool) -> None:
        self.microphone_enabled = enabled
        self._render()

    def refresh(self) -> None:
        """Measure outside the interface thread, and only while someone is looking."""
        if self._measuring or not self.isVisible():
            return
        self._measuring = True
        Thread(target=self._measure, daemon=True).start()

    def _measure(self) -> None:
        status: dict[str, object] = {}
        try:
            status = system_status()
        finally:
            try:
                self.status_ready.emit(status)
            except RuntimeError:
                pass  # a janela foi fechada durante a medição

    def _show_status(self, status: dict[str, object]) -> None:
        self._measuring = False
        self._status = status
        self._render()

    def _render(self) -> None:
        status = self._status
        stt = "n/d" if self.last_stt_seconds is None else f"{self.last_stt_seconds:.2f}s"
        llm = "n/d" if self.last_llm_seconds is None else f"{self.last_llm_seconds:.2f}s"
        mic = "ligado" if self.microphone_enabled else "mudo"
        lines = [
            f"CPU: {_value(status, 'cpu_percent')}%",
            f"RAM: {status.get('ram_used_mb'):.0f}/{status.get('ram_total_mb'):.0f} MB"
            if status.get("ram_used_mb") is not None and status.get("ram_total_mb") is not None
            else "RAM: n/d",
            f"GPU: {status.get('gpu_name') or 'n/d'}",
            f"VRAM: {_value(status, 'vram_used_mb')}/{_value(status, 'vram_total_mb')} MB",
            f"Temperatura GPU: {_value(status, 'gpu_temperature_c')} °C",
            f"LLM: {self.settings.llm.model}",
            f"STT: {self.settings.stt.engine} {self.settings.stt.model}",
            f"TTS: {self.settings.tts.voice}",
            f"Transcrição: {stt}",
            f"Geração: {llm}",
            f"Microfone: {mic}",
        ]
        self.body.setText("\n".join(lines))


def _value(status: dict[str, object], key: str) -> str:
    value = status.get(key)
    return f"{value:.0f}" if isinstance(value, (int, float)) else "n/d"
