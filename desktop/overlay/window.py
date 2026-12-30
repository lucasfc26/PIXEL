"""Frameless always-on-top PIXEL overlay."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QWheelEvent
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from desktop.overlay.orb import OrbWidget
from desktop.theme import STATE_LABELS


class OverlayWindow(QWidget):
    clicked = Signal()
    resized = Signal(int)
    moved = Signal()

    def __init__(self, size: int = 168, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset: QPoint | None = None
        self._press_pos: QPoint | None = None
        self._dragged = False
        self.setWindowTitle("PIXEL")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedSize(size, size + 28)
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
        self.hint = QLabel("PIXEL", self)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setStyleSheet(
            "color: #8AA4C2; font-size: 10px; background: rgba(4, 9, 16, 140);"
            "border-radius: 7px; padding: 1px 6px;"
        )
        layout.addWidget(self.orb, 1)
        layout.addWidget(self.status)
        layout.addWidget(self.hint)

    def apply_flags(self, always_on_top: bool) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def set_overlay_size(self, size: int) -> None:
        size = max(112, min(280, int(size)))
        self.setFixedSize(size, size + 28)
        self.resized.emit(size)

    def set_state(self, state: str, message: str | None = None) -> None:
        self.orb.set_state(state)
        self.status.setText(message or STATE_LABELS.get(state, state))

    def set_level(self, rms: float) -> None:
        self.orb.set_level(rms)

    def paintEvent(self, event) -> None:  # noqa: ANN001, N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(7, 17, 31, 40))
        painter.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 28, 28)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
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
        if event.button() == Qt.MouseButton.LeftButton and not self._dragged:
            self.clicked.emit()
        self._drag_offset = None
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802
        delta = 8 if event.angleDelta().y() > 0 else -8
        self.set_overlay_size(self.width() + delta)
        event.accept()
