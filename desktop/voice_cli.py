"""Provisional voice interface for FASE 2."""

from __future__ import annotations

from ai.audio.capture import MicrophoneCapture
from ai.audio.devices import choose_input_device, describe_input_device
from ai.audio.echo import EchoGuard
from ai.audio.player import AudioPlayer
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.engine import SpeechEngine
from ai.vad.silero import SileroVad
from core.assistant.service import AssistantService
from core.orchestration.voice_loop import VoiceCallback, VoiceLoop
from integrations.windows.audio.endpoints import INPUT, OUTPUT, default_endpoint_id
from infrastructure.configuration.loader import PixelSettings
from infrastructure.monitoring.resources import capture_resources


def build_voice_loop(
    settings: PixelSettings,
    assistant: AssistantService,
    on_event: VoiceCallback | None = None,
    verbose: bool = True,
) -> VoiceLoop:
    input_device = choose_input_device(settings.audio.input_device)
    if verbose:
        print(f"Microfone selecionado: {describe_input_device(input_device)}")
    return VoiceLoop(
        settings=settings,
        assistant=assistant,
        capture=MicrophoneCapture(
            sample_rate=settings.audio.sample_rate,
            blocksize=512,
            device=input_device,
        ),
        vad=SileroVad(settings.vad.model_path, threshold=settings.vad.threshold),
        stt=WhisperEngine(settings.stt),
        tts=SpeechEngine(settings.tts),
        player=AudioPlayer(
            device=settings.audio.output_device,
            chunk_ms=settings.audio.playback_chunk_ms,
            volume=settings.tts.volume,
        ),
        echo_guard=EchoGuard(
            sample_rate=settings.audio.sample_rate,
            correlation_threshold=settings.audio.echo_correlation_threshold,
        ),
        on_event=on_event,
        audio_ids=lambda: (default_endpoint_id(OUTPUT), default_endpoint_id(INPUT)),
    )


def run_voice_chat(settings: PixelSettings, assistant: AssistantService) -> int:
    print(capture_resources().render())
    loop = build_voice_loop(settings, assistant)
    loop.run()
    return 0
