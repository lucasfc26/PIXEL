"""Live diagnostics panel for RAM, GPU, models and latency."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from desktop.theme import BORDER, CYAN, MUTED, PANEL, SOFT_WHITE
from infrastructure.configuration.loader import PixelSettings
from integrations.windows.system.monitor import system_status


class DiagnosticsPanel(QWidget):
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
        self._timer.timeout.connect(self.refresh)
        self._timer.start(1500)
        self.refresh()

    def set_metrics(self, stt_seconds: float | None = None, llm_seconds: float | None = None) -> None:
        if stt_seconds is not None:
            self.last_stt_seconds = stt_seconds
        if llm_seconds is not None:
            self.last_llm_seconds = llm_seconds
        self.refresh()

    def set_microphone_enabled(self, enabled: bool) -> None:
        self.microphone_enabled = enabled
        self.refresh()

    def refresh(self) -> None:
        status = system_status()
        stt = "n/d" if self.last_stt_seconds is None else f"{self.last_stt_seconds:.2f}s"
        llm = "n/d" if self.last_llm_seconds is None else f"{self.last_llm_seconds:.2f}s"
        mic = "ligado" if self.microphone_enabled else "mudo"
        lines = [
            f"CPU: {status.get('cpu_percent')}%",
            f"RAM: {status.get('ram_used_mb'):.0f}/{status.get('ram_total_mb'):.0f} MB"
            if status.get("ram_used_mb") is not None and status.get("ram_total_mb") is not None
            else "RAM: n/d",
            f"GPU: {status.get('gpu_name') or 'n/d'}",
            f"VRAM: {status.get('vram_used_mb')}/{status.get('vram_total_mb')} MB",
            f"Temperatura GPU: {status.get('gpu_temperature_c')} °C",
            f"LLM: {self.settings.llm.model}",
            f"STT: {self.settings.stt.engine} {self.settings.stt.model}",
            f"TTS: {self.settings.tts.voice}",
            f"Transcrição: {stt}",
            f"Geração: {llm}",
            f"Microfone: {mic}",
        ]
        self.body.setText("\n".join(lines))
