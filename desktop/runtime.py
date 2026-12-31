"""Background voice runtime for the desktop overlay."""

from __future__ import annotations

import logging
from threading import Thread

from PySide6.QtCore import QObject, QThread, Signal, Slot

from ai.audio.devices import describe_input_device, choose_input_device
from core.assistant.service import AssistantService
from core.orchestration.voice_loop import VoiceLoop
from desktop.voice_cli import build_voice_loop
from infrastructure.configuration.loader import PixelSettings


logger = logging.getLogger(__name__)


class VoiceWorker(QObject):
    event = Signal(str, object)
    finished = Signal()

    def __init__(self, settings: PixelSettings, assistant: AssistantService) -> None:
        super().__init__()
        self.settings = settings
        self.assistant = assistant
        self.loop: VoiceLoop | None = None

    @Slot()
    def run(self) -> None:
        try:
            self.event.emit("state", {"state": "processing", "message": "Carregando modelos..."})
            Thread(target=self._warm_up_model, daemon=True).start()
            microphone = describe_input_device(choose_input_device(self.settings.audio.input_device))
            self.loop = build_voice_loop(
                self.settings,
                self.assistant,
                on_event=self._forward,
                verbose=False,
            )
            voice_control = getattr(self.assistant, "voice_control", None)
            if voice_control is not None:
                voice_control.bind(self.loop.tts.reload)
            self.event.emit("ready", {"microphone": microphone})
            self.loop.run()
        except Exception as exc:  # noqa: BLE001
            self.event.emit("error", {"message": str(exc)})
        finally:
            self.finished.emit()

    def _warm_up_model(self) -> None:
        try:
            self.assistant.client.warm_up()
        except Exception:  # noqa: BLE001
            logger.exception("Não foi possível adiantar a carga do modelo")

    def _forward(self, kind: str, payload: dict) -> None:
        self.event.emit(kind, payload)

    def stop(self) -> None:
        if self.loop is not None:
            self.loop.stop()

    def interrupt(self) -> None:
        if self.loop is not None:
            self.loop.interrupt()

    def set_microphone_enabled(self, enabled: bool) -> None:
        if self.loop is not None:
            self.loop.set_microphone_enabled(enabled)

    def set_volume(self, volume: float) -> None:
        self.settings.tts.volume = volume
        if self.loop is not None:
            self.loop.tts.settings.volume = volume
            self.loop.player.volume = volume

    def apply_voice_settings(self, payload: dict) -> None:
        self.settings.tts.length_scale = float(payload["length_scale"])
        self.settings.vad.threshold = float(payload["vad_threshold"])
        self.settings.vad.end_silence_ms = int(payload["end_silence_ms"])
        self.settings.vad.barge_in_enabled = bool(payload["barge_in"])
        if self.loop is not None:
            self.loop.tts.settings.length_scale = self.settings.tts.length_scale
            self.loop.collector.end_silence_samples = int(
                self.settings.audio.sample_rate * self.settings.vad.end_silence_ms / 1000
            )
            self.loop.vad.threshold = self.settings.vad.threshold

    def reload_voice(self) -> None:
        if self.loop is not None:
            self.loop.tts.reload()


class VoiceRuntime(QObject):
    event = Signal(str, object)

    def __init__(self, settings: PixelSettings, assistant: AssistantService) -> None:
        super().__init__()
        self.settings = settings
        self.assistant = assistant
        self.thread: QThread | None = None
        self.worker: VoiceWorker | None = None

    def start(self) -> None:
        self.stop()
        self.thread = QThread()
        self.worker = VoiceWorker(self.settings, self.assistant)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.event.connect(self.event.emit)
        self.worker.finished.connect(self.thread.quit)
        self.thread.start()

    def stop(self) -> None:
        if self.worker is not None:
            self.worker.stop()
        if self.thread is not None:
            self.thread.quit()
            self.thread.wait(8000)
        self.worker = None
        self.thread = None

    def interrupt(self) -> None:
        if self.worker is not None:
            self.worker.interrupt()

    def set_microphone_enabled(self, enabled: bool) -> None:
        if self.worker is not None:
            self.worker.set_microphone_enabled(enabled)

    def set_volume(self, volume: float) -> None:
        if self.worker is not None:
            self.worker.set_volume(volume)

    def apply_voice_settings(self, payload: dict) -> None:
        if self.worker is not None:
            self.worker.apply_voice_settings(payload)

    def reload_voice(self) -> None:
        if self.worker is not None:
            self.worker.reload_voice()
