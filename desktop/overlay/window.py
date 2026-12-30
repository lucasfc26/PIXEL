"""Frameless always-on-top PIXEL overlay."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QWheelEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from desktop.overlay.orb import OrbWidget
from desktop.theme import STATE_LABELS


class OverlayWindow(QWidget):
    clicked = Signal()
    resized = Signal(int)
    moved = Signal()
    microphone_toggled = Signal(bool)

    def __init__(self, size: int = 168, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset: QPoint | None = None
        self._press_pos: QPoint | None = None
        self._dragged = False
        self._mic_enabled = True
        self.setWindowTitle("PIXEL")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedSize(size, size + 52)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 4)
        layout.setSpacing(2)
        self.orb = OrbWidget(self)
        self.status = QLabel("Disponível", self)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet(
            "color: #E8F4FF; font-size: 11px; background: rgba(4, 9, 16, 170);"
            "border-radius: 8px; padding: 2px 8px;"
        )
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(4)
        self.hint = QLabel("PIXEL", self)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setStyleSheet(
            "color: #8AA4C2; font-size: 10px; background: rgba(4, 9, 16, 140);"
            "border-radius: 7px; padding: 1px 6px;"
        )
        self.mic_btn = QPushButton("Mic", self)
        self.mic_btn.setFixedSize(40, 22)
        self.mic_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic_btn.setToolTip("Ligar ou silenciar o microfone da conversa")
        self.mic_btn.clicked.connect(self._toggle_microphone)
        footer.addWidget(self.hint, 1)
        footer.addWidget(self.mic_btn)
        layout.addWidget(self.orb, 1)
        layout.addWidget(self.status)
        layout.addLayout(footer)
        self.set_microphone_enabled(True)

    def apply_flags(self, always_on_top: bool) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def set_overlay_size(self, size: int) -> None:
        size = max(112, min(280, int(size)))
        self.setFixedSize(size, size + 52)
        self.resized.emit(size)

    def set_microphone_enabled(self, enabled: bool) -> None:
        self._mic_enabled = enabled
        self.mic_btn.setText("Mic" if enabled else "Mudo")
        if enabled:
            self.mic_btn.setStyleSheet(
                "QPushButton { color: #E8F4FF; font-size: 10px; background: rgba(47, 123, 255, 90);"
                "border: 1px solid #3EE0FF; border-radius: 8px; padding: 1px 4px; }"
                "QPushButton:hover { background: rgba(62, 224, 255, 80); }"
            )
        else:
            self.mic_btn.setStyleSheet(
                "QPushButton { color: #FFD6D6; font-size: 10px; background: rgba(180, 48, 64, 140);"
                "border: 1px solid #FF8A8A; border-radius: 8px; padding: 1px 4px; }"
                "QPushButton:hover { background: rgba(210, 64, 80, 170); }"
            )

    def _toggle_microphone(self) -> None:
        self.set_microphone_enabled(not self._mic_enabled)
        self.microphone_toggled.emit(self._mic_enabled)

    def set_state(self, state: str, message: str | None = None) -> None:
        self.orb.set_state(state)
        self.status.setText(message or STATE_LABELS.get(state, state))
        colors = {
            "idle": "#E8F4FF",
            "listening": "#3EE0FF",
            "processing": "#8AA4C2",
            "speaking": "#7CFFB2",
            "error": "#FFB020",
        }
        color = colors.get(state, "#E8F4FF")
        self.status.setStyleSheet(
            f"color: {color}; font-size: 11px; background: rgba(4, 9, 16, 170);"
            "border-radius: 8px; padding: 2px 8px;"
        )

    def set_level(self, rms: float) -> None:
        self.orb.set_level(rms)

    def paintEvent(self, event) -> None:  # noqa: ANN001, N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(7, 17, 31, 40))
        painter.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 28, 28)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._hits_mic_button(event):
            super().mousePressEvent(event)
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.globalPosition().toPoint()
            self._drag_offset = self._press_pos - self.frameGeometry().topLeft()
            self._dragged = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            current = event.globalPosition().toPoint()
            if self._press_pos is not None and (current - self._press_pos).manhattanLength() > 6:
                self._dragged = True
            self.move(current - self._drag_offset)
            self.moved.emit()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._hits_mic_button(event):
            self._drag_offset = None
            self._press_pos = None
            super().mouseReleaseEvent(event)
            return
        if event.button() == Qt.MouseButton.LeftButton and not self._dragged:
            self.clicked.emit()
        self._drag_offset = None
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def _hits_mic_button(self, event: QMouseEvent) -> bool:
        return self.mic_btn.geometry().contains(event.position().toPoint())

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        delta = 8 if event.angleDelta().y() > 0 else -8
        self.set_overlay_size(self.width() + delta)
        event.accept()
