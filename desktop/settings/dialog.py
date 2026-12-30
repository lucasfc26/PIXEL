"""Initial settings dialog for FASE 3."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSlider,
    QVBoxLayout,
)

from ai.audio.devices import list_input_devices, list_output_devices
from desktop.position import desktop_settings
from infrastructure.configuration.loader import PixelSettings


class SettingsDialog(QDialog):
    applied = Signal(dict)

    def __init__(self, settings: PixelSettings, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setWindowTitle("Configurações do PIXEL")
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.resize(420, 360)
        stored = desktop_settings()
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.always_on_top = QCheckBox("Sempre no topo")
        self.always_on_top.setChecked(stored.value("desktop/always_on_top", settings.desktop.always_on_top, bool))
        self.animations = QCheckBox("Animações")
        self.animations.setChecked(stored.value("desktop/animations", settings.desktop.animations, bool))

        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(40, 100)
        opacity_value = float(stored.value("desktop/opacity", settings.desktop.opacity))
        self.opacity.setValue(int(opacity_value * 100))

        self.size = QSlider(Qt.Orientation.Horizontal)
        self.size.setRange(112, 280)
        self.size.setValue(int(stored.value("overlay/size", settings.desktop.overlay_size)))

        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        volume_value = float(stored.value("audio/volume", settings.tts.volume))
        self.volume.setValue(int(volume_value * 100))

        self.microphone = QComboBox()
        self.microphone.addItem("Padrão do Windows", None)
        for index, name in list_input_devices():
            self.microphone.addItem(f"{name} ({index})", index)
        current_mic = stored.value("audio/input_device", settings.audio.input_device)
        self._select_device(self.microphone, current_mic)

        self.output = QComboBox()
        self.output.addItem("Padrão do Windows", None)
        for index, name in list_output_devices():
            self.output.addItem(f"{name} ({index})", index)
        current_out = stored.value("audio/output_device", settings.audio.output_device)
        self._select_device(self.output, current_out)

        form.addRow(self.always_on_top)
        form.addRow(self.animations)
        form.addRow("Opacidade", self.opacity)
        form.addRow("Tamanho do overlay", self.size)
        form.addRow("Volume", self.volume)
        form.addRow("Microfone", self.microphone)
        form.addRow("Saída de áudio", self.output)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _select_device(self, combo: QComboBox, value: object) -> None:
        if value in {None, "", "None"}:
            combo.setCurrentIndex(0)
            return
        index = combo.findData(int(value))
        combo.setCurrentIndex(index if index >= 0 else 0)

    def _save(self) -> None:
        payload = {
            "always_on_top": self.always_on_top.isChecked(),
            "animations": self.animations.isChecked(),
            "opacity": self.opacity.value() / 100,
            "overlay_size": self.size.value(),
            "volume": self.volume.value() / 100,
            "input_device": self.microphone.currentData(),
            "output_device": self.output.currentData(),
        }
        stored = desktop_settings()
        stored.setValue("desktop/always_on_top", payload["always_on_top"])
        stored.setValue("desktop/animations", payload["animations"])
        stored.setValue("desktop/opacity", payload["opacity"])
        stored.setValue("overlay/size", payload["overlay_size"])
        stored.setValue("audio/volume", payload["volume"])
        stored.setValue("audio/input_device", payload["input_device"])
        stored.setValue("audio/output_device", payload["output_device"])
        stored.sync()
        self.applied.emit(payload)
        self.accept()
