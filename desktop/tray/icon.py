"""System tray integration for the resident assistant."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from desktop.theme import CYAN, ELECTRIC, NAVY


def build_tray_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    gradient = QRadialGradient(24, 22, 28)
    gradient.setColorAt(0.0, QColor(CYAN))
    gradient.setColorAt(0.7, QColor(ELECTRIC))
    gradient.setColorAt(1.0, QColor(NAVY))
    painter.setBrush(gradient)
    painter.setPen(QColor(CYAN))
    painter.drawEllipse(8, 8, 48, 48)
    painter.end()
    return QIcon(pixmap)


class TrayController(QObject):
    show_requested = Signal()
    expand_requested = Signal()
    settings_requested = Signal()
    diagnostics_requested = Signal()
    quit_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.icon = QSystemTrayIcon(build_tray_icon(), parent)
        self.icon.setToolTip("PIXEL")
        menu = QMenu(parent)
        show_action = QAction("Mostrar overlay", menu)
        expand_action = QAction("Abrir painel", menu)
        settings_action = QAction("Configurações", menu)
        diagnostics_action = QAction("Diagnóstico", menu)
        quit_action = QAction("Sair", menu)
        show_action.triggered.connect(self.show_requested.emit)
        expand_action.triggered.connect(self.expand_requested.emit)
        settings_action.triggered.connect(self.settings_requested.emit)
        diagnostics_action.triggered.connect(self.diagnostics_requested.emit)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(show_action)
        menu.addAction(expand_action)
        menu.addAction(settings_action)
        menu.addAction(diagnostics_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(self._on_activated)

    def show(self) -> None:
        self.icon.show()

    def hide(self) -> None:
        self.icon.hide()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_requested.emit()
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.expand_requested.emit()
