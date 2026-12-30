"""Provisional voice interface for FASE 2."""

from __future__ import annotations

from ai.audio.capture import MicrophoneCapture
from ai.audio.devices import choose_input_device
from ai.audio.echo import EchoGuard
from ai.audio.player import AudioPlayer
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.piper_engine import PiperEngine
from ai.vad.silero import SileroVad
from core.assistant.service import AssistantService
from core.orchestration.voice_loop import VoiceLoop
from infrastructure.configuration.loader import PixelSettings
from infrastructure.monitoring.resources import capture_resources


def run_voice_chat(settings: PixelSettings, assistant: AssistantService) -> int:
    print(capture_resources().render())
    input_device = choose_input_device(settings.audio.input_device)
    print(f"Microfone selecionado: {input_device if input_device is not None else 'padrão do sistema'}")
    loop = VoiceLoop(
        settings=settings,
        assistant=assistant,
        capture=MicrophoneCapture(
            sample_rate=settings.audio.sample_rate,
            blocksize=512,
            device=input_device,
        ),
        vad=SileroVad(settings.vad.model_path, threshold=settings.vad.threshold),
        stt=WhisperEngine(settings.stt),
        tts=PiperEngine(settings.tts),
        player=AudioPlayer(
            device=settings.audio.output_device,
            chunk_ms=settings.audio.playback_chunk_ms,
            volume=settings.tts.volume,
        ),
        echo_guard=EchoGuard(
            sample_rate=settings.audio.sample_rate,
            correlation_threshold=settings.audio.echo_correlation_threshold,
        ),
    )
    loop.run()
    return 0
