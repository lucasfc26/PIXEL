"""Animated PIXEL orb for overlay states."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from desktop.theme import CYAN, ELECTRIC, ERROR, NAVY, SOFT_WHITE


class OrbWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.state = "idle"
        self.level = 0.0
        self.animations_enabled = True
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_state(self, state: str) -> None:
        self.state = state
        self.update()

    def set_level(self, rms: float) -> None:
        self.level = max(0.0, min(1.0, rms * 8.0))
        if not self.animations_enabled:
            self.update()

    def set_animations_enabled(self, enabled: bool) -> None:
        self.animations_enabled = enabled
        if enabled:
            self._timer.start(16)
        else:
            self._timer.stop()
            self.update()

    def _tick(self) -> None:
        speed = {
            "idle": 0.035,
            "listening": 0.08,
            "processing": 0.12,
            "speaking": 0.1,
            "error": 0.04,
        }.get(self.state, 0.04)
        self._phase = (self._phase + speed) % (math.tau)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001, N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        cx = self.width() / 2
        cy = self.height() / 2
        breath = 1.0
        if self.animations_enabled and self.state == "idle":
            breath = 1.0 + 0.035 * math.sin(self._phase)
        radius = side * 0.28 * breath
        accent = QColor(ERROR if self.state == "error" else CYAN)

        glow = QRadialGradient(QPointF(cx, cy), radius * 2.1)
        glow.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 90))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(cx, cy), radius * 2.1, radius * 2.1)

        if self.state in {"listening", "speaking"}:
            self._draw_waves(painter, cx, cy, radius, accent)
        if self.state == "processing":
            self._draw_spinner(painter, cx, cy, radius, accent)

        body = QRadialGradient(QPointF(cx - radius * 0.25, cy - radius * 0.3), radius * 1.3)
        body.setColorAt(0.0, QColor(SOFT_WHITE))
        body.setColorAt(0.28, QColor(CYAN))
        body.setColorAt(0.72, QColor(ELECTRIC))
        body.setColorAt(1.0, QColor(NAVY))
        painter.setBrush(body)
        painter.drawEllipse(QPointF(cx, cy), radius, radius)

        painter.setPen(QPen(QColor(232, 244, 255, 180), 1.4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), radius, radius)

    def _draw_waves(self, painter: QPainter, cx: float, cy: float, radius: float, accent: QColor) -> None:
        amplitude = 0.08 + self.level * 0.18
        for index in range(3):
            wave_radius = radius * (1.25 + index * 0.22 + amplitude * math.sin(self._phase + index))
            alpha = 140 - index * 35
            painter.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), alpha), 2.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), wave_radius, wave_radius)

    def _draw_spinner(self, painter: QPainter, cx: float, cy: float, radius: float, accent: QColor) -> None:
        painter.setPen(QPen(accent, 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        rect = QRectF(cx - radius * 1.35, cy - radius * 1.35, radius * 2.7, radius * 2.7)
        start = int((-self._phase * 180 / math.pi) * 16)
        painter.drawArc(rect, start, 110 * 16)
