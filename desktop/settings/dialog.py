"""Complete settings dialog for daily PIXEL use."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ai.audio.devices import list_input_devices, list_output_devices
from desktop.position import desktop_settings
from desktop.startup import is_startup_enabled
from infrastructure.configuration.loader import PixelSettings


class SettingsDialog(QDialog):
    applied = Signal(dict)

    def __init__(self, settings: PixelSettings, parent=None) -> None:  # noqa: ANN001
        super().__init__(parent)
        self.setWindowTitle("Configurações do PIXEL")
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.resize(480, 460)
        stored = desktop_settings()
        layout = QVBoxLayout(self)
        tabs = QTabWidget(self)

        general = QWidget()
        general_form = QFormLayout(general)
        self.start_with_windows = QCheckBox("Inicializar com o Windows")
        self.start_with_windows.setChecked(
            stored.value("desktop/start_with_windows", is_startup_enabled(), bool)
        )
        self.start_minimized = QCheckBox("Iniciar minimizado")
        self.start_minimized.setChecked(
            stored.value("desktop/start_minimized", settings.desktop.start_minimized, bool)
        )
        general_form.addRow(self.start_with_windows)
        general_form.addRow(self.start_minimized)
        tabs.addTab(general, "Geral")

        voice = QWidget()
        voice_form = QFormLayout(voice)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(int(float(stored.value("audio/volume", settings.tts.volume)) * 100))
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setRange(70, 140)
        length_scale = float(stored.value("tts/length_scale", settings.tts.length_scale))
        self.speed.setValue(int(round(100 / max(length_scale, 0.5))))
        self.vad = QSlider(Qt.Orientation.Horizontal)
        self.vad.setRange(20, 90)
        self.vad.setValue(int(float(stored.value("vad/threshold", settings.vad.threshold)) * 100))
        self.silence = QSlider(Qt.Orientation.Horizontal)
        self.silence.setRange(300, 1500)
        self.silence.setValue(int(stored.value("vad/end_silence_ms", settings.vad.end_silence_ms)))
        self.barge_in = QCheckBox("Interrupção por voz")
        self.barge_in.setChecked(stored.value("vad/barge_in", True, bool))
        self.microphone = QComboBox()
        self.microphone.addItem("Padrão do Windows", None)
        for index, name in list_input_devices():
            self.microphone.addItem(f"{name} ({index})", index)
        self._select_device(self.microphone, stored.value("audio/input_device", settings.audio.input_device))
        self.output = QComboBox()
        self.output.addItem("Padrão do Windows", None)
        for index, name in list_output_devices():
            self.output.addItem(f"{name} ({index})", index)
        self._select_device(self.output, stored.value("audio/output_device", settings.audio.output_device))
        self.tts_voice = QComboBox()
        self.tts_voice.addItem("Faber masculina", "pt_BR-faber-medium")
        self.tts_voice.addItem("Dii feminina", "pt_BR-dii-high")
        current_voice = str(stored.value("tts/voice", settings.tts.voice))
        voice_index = self.tts_voice.findData(current_voice)
        self.tts_voice.setCurrentIndex(voice_index if voice_index >= 0 else 0)
        voice_form.addRow("Volume", self.volume)
        voice_form.addRow("Velocidade da fala", self.speed)
        voice_form.addRow("Sensibilidade do VAD", self.vad)
        voice_form.addRow("Silêncio para encerrar (ms)", self.silence)
        voice_form.addRow(self.barge_in)
        voice_form.addRow("Microfone", self.microphone)
        voice_form.addRow("Saída de áudio", self.output)
        voice_form.addRow("Voz do PIXEL", self.tts_voice)
        tabs.addTab(voice, "Voz")

        intelligence = QWidget()
        intelligence_form = QFormLayout(intelligence)
        self.temperature = QSlider(Qt.Orientation.Horizontal)
        self.temperature.setRange(10, 120)
        self.temperature.setValue(int(float(stored.value("llm/temperature", settings.llm.temperature)) * 100))
        intelligence_form.addRow("Temperatura", self.temperature)
        intelligence_form.addRow("Modelo LLM", self._readonly(settings.llm.model))
        intelligence_form.addRow("Modelo STT", self._readonly(settings.stt.model))
        intelligence_form.addRow("Voz TTS", self._readonly(settings.tts.voice))
        tabs.addTab(intelligence, "Inteligência")

        appearance = QWidget()
        appearance_form = QFormLayout(appearance)
        self.always_on_top = QCheckBox("Sempre no topo")
        self.always_on_top.setChecked(stored.value("desktop/always_on_top", settings.desktop.always_on_top, bool))
        self.animations = QCheckBox("Animações")
        self.animations.setChecked(stored.value("desktop/animations", settings.desktop.animations, bool))
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(40, 100)
        self.opacity.setValue(int(float(stored.value("desktop/opacity", settings.desktop.opacity)) * 100))
        self.size = QSlider(Qt.Orientation.Horizontal)
        self.size.setRange(112, 280)
        self.size.setValue(int(stored.value("overlay/size", settings.desktop.overlay_size)))
        appearance_form.addRow(self.always_on_top)
        appearance_form.addRow(self.animations)
        appearance_form.addRow("Opacidade", self.opacity)
        appearance_form.addRow("Tamanho do overlay", self.size)
        tabs.addTab(appearance, "Aparência")

        memory = QWidget()
        memory_form = QFormLayout(memory)
        self.extract_facts = QCheckBox("Extrair fatos da conversa")
        self.extract_facts.setChecked(stored.value("memory/extract_facts", settings.memory.extract_facts, bool))
        memory_form.addRow(self.extract_facts)
        tabs.addTab(memory, "Memória")

        security = QWidget()
        security_form = QFormLayout(security)
        self.tools_enabled = QCheckBox("Ferramentas do Windows habilitadas")
        self.tools_enabled.setChecked(stored.value("tools/enabled", True, bool))
        self.confirm_dangerous = QCheckBox("Pedir confirmação para ações sensíveis")
        self.confirm_dangerous.setChecked(True)
        self.confirm_dangerous.setEnabled(False)
        security_form.addRow(self.tools_enabled)
        security_form.addRow(self.confirm_dangerous)
        tabs.addTab(security, "Segurança")

        layout.addWidget(tabs)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _readonly(self, text: str):
        from PySide6.QtWidgets import QLabel

        label = QLabel(text)
        return label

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
            "start_with_windows": self.start_with_windows.isChecked(),
            "start_minimized": self.start_minimized.isChecked(),
            "length_scale": 100 / max(self.speed.value(), 1),
            "vad_threshold": self.vad.value() / 100,
            "end_silence_ms": self.silence.value(),
            "barge_in": self.barge_in.isChecked(),
            "temperature": self.temperature.value() / 100,
            "extract_facts": self.extract_facts.isChecked(),
            "tools_enabled": self.tools_enabled.isChecked(),
            "tts_voice": self.tts_voice.currentData(),
        }
        stored = desktop_settings()
        stored.setValue("desktop/always_on_top", payload["always_on_top"])
        stored.setValue("desktop/animations", payload["animations"])
        stored.setValue("desktop/opacity", payload["opacity"])
        stored.setValue("overlay/size", payload["overlay_size"])
        stored.setValue("audio/volume", payload["volume"])
        stored.setValue("audio/input_device", payload["input_device"])
        stored.setValue("audio/output_device", payload["output_device"])
        stored.setValue("desktop/start_with_windows", payload["start_with_windows"])
        stored.setValue("desktop/start_minimized", payload["start_minimized"])
        stored.setValue("tts/length_scale", payload["length_scale"])
        stored.setValue("vad/threshold", payload["vad_threshold"])
        stored.setValue("vad/end_silence_ms", payload["end_silence_ms"])
        stored.setValue("vad/barge_in", payload["barge_in"])
        stored.setValue("llm/temperature", payload["temperature"])
        stored.setValue("memory/extract_facts", payload["extract_facts"])
        stored.setValue("tools/enabled", payload["tools_enabled"])
        stored.setValue("tts/voice", payload["tts_voice"])
        stored.sync()
        self.applied.emit(payload)
        self.accept()
