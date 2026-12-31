"""Persist and clamp overlay geometry across monitors."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSettings
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget


SETTINGS_ORG = "PIXEL"
SETTINGS_APP = "PIXEL"
PREFERENCES_VERSION = 3


def desktop_settings() -> QSettings:
    return QSettings(SETTINGS_ORG, SETTINGS_APP)


def migrate_preferences(stored: QSettings) -> None:
    """Drop saved values that only repeat old defaults, so the new ones apply.

    The dialog saves every field at once, which froze defaults nobody chose.
    """
    version = int(stored.value("preferences/version", 1))
    if version >= PREFERENCES_VERSION:
        return
    if version < 2:
        for key, old_default in (("vad/end_silence_ms", 650.0), ("llm/temperature", 0.4)):
            if stored.contains(key) and float(stored.value(key)) == old_default:
                stored.remove(key)
    if stored.value("tts/voice") == "pt_BR-faber-medium":
        stored.remove("tts/voice")
    stored.setValue("preferences/version", PREFERENCES_VERSION)


def clamp_rect(rect: QRect) -> QRect:
    screens = QGuiApplication.screens()
    if not screens:
        return rect
    for screen in screens:
        if screen.availableGeometry().intersects(rect):
            area = screen.availableGeometry()
            x = min(max(rect.x(), area.left()), area.right() - rect.width() + 1)
            y = min(max(rect.y(), area.top()), area.bottom() - rect.height() + 1)
            return QRect(x, y, rect.width(), rect.height())
    primary = QGuiApplication.primaryScreen()
    area = primary.availableGeometry() if primary else screens[0].availableGeometry()
    x = area.right() - rect.width() - 24
    y = area.bottom() - rect.height() - 24
    return QRect(x, y, rect.width(), rect.height())


def restore_position(widget: QWidget, fallback: QPoint | None = None) -> None:
    settings = desktop_settings()
    stored = settings.value("overlay/pos")
    if isinstance(stored, QPoint):
        widget.move(clamp_rect(QRect(stored, widget.size())).topLeft())
        return
    if fallback is not None:
        widget.move(fallback)
        return
    screen = QGuiApplication.primaryScreen()
    if screen is None:
        return
    area = screen.availableGeometry()
    widget.move(area.right() - widget.width() - 28, area.bottom() - widget.height() - 28)


def save_position(widget: QWidget) -> None:
    settings = desktop_settings()
    settings.setValue("overlay/pos", widget.pos())
    settings.setValue("overlay/size", widget.width())
    settings.sync()
