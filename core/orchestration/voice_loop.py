"""Continuous voice loop with streaming TTS and barge-in."""

from __future__ import annotations

import logging
from collections.abc import Callable
from threading import Event

import numpy as np

from ai.audio.capture import MicrophoneCapture
from ai.audio.echo import EchoGuard
from ai.audio.player import AudioPlayer
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.piper_engine import PiperEngine
from ai.tts.segmenter import SpeechSegmenter
from ai.vad.silero import SileroVad, UtteranceCollector
from core.assistant.service import AssistantService
from infrastructure.configuration.loader import PixelSettings

logger = logging.getLogger(__name__)

VoiceCallback = Callable[[str, dict], None]


class VoiceLoop:
    def __init__(
        self,
        settings: PixelSettings,
        assistant: AssistantService,
        capture: MicrophoneCapture,
        vad: SileroVad,
        stt: WhisperEngine,
        tts: PiperEngine,
        player: AudioPlayer,
        echo_guard: EchoGuard,
        on_event: VoiceCallback | None = None,
    ) -> None:
        self.settings = settings
        self.assistant = assistant
        self.capture = capture
        self.vad = vad
        self.stt = stt
        self.tts = tts
        self.player = player
        self.echo_guard = echo_guard
        self.on_event = on_event
        self.collector = UtteranceCollector(
            sample_rate=settings.audio.sample_rate,
            min_speech_ms=settings.vad.min_speech_ms,
            end_silence_ms=settings.vad.end_silence_ms,
            max_segment_seconds=settings.vad.max_segment_seconds,
        )
        self.segmenter = SpeechSegmenter()
        self._stop = Event()
        self._mic_enabled = Event()
        self._mic_enabled.set()
        self._interrupt = Event()
        self._barge_hits = 0
        self._listen_state = "idle"

    def stop(self) -> None:
        self._stop.set()
        self.player.stop()
        self.capture.stop()

    def set_microphone_enabled(self, enabled: bool) -> None:
        if enabled:
            self._mic_enabled.set()
        else:
            self._mic_enabled.clear()
        self._emit("mic", {"enabled": enabled})

    def interrupt(self) -> None:
        self._interrupt.set()
        self.player.stop()

    def run(self) -> None:
        self.capture.start()
        self._set_listen_state("idle")
        print("PIXEL voz — fale naturalmente. Ctrl+C para sair.")
        print("Escutando...")
        try:
            while not self._stop.is_set():
                chunk = self.capture.read(timeout=0.2)
                if chunk is None:
                    continue
                self._emit("level", {"rms": float(np.sqrt(np.mean(np.square(chunk))))})
                if not self._mic_enabled.is_set():
                    self._set_listen_state("idle")
                    continue
                utterance = self._consume_listen_chunk(chunk)
                if self.collector.in_speech:
                    self._set_listen_state("listening")
                elif utterance is None:
                    self._set_listen_state("idle")
                if utterance is None:
                    continue
                self._handle_utterance(utterance)
                if not self._stop.is_set():
                    self._set_listen_state("idle")
                    print("Escutando...")
        except KeyboardInterrupt:
            print("\nPIXEL encerrado.")
        except Exception as exc:
            logger.exception("Falha no loop de voz")
            self._emit("error", {"message": str(exc)})
        finally:
            self.stop()

    def _consume_listen_chunk(self, chunk: np.ndarray) -> np.ndarray | None:
        speech = self.vad.is_speech(chunk, self.settings.vad.threshold)
        return self.collector.push(chunk, speech)

    def _handle_utterance(self, audio: np.ndarray) -> None:
        self._emit("state", {"state": "processing"})
        print("Transcrevendo...")
        started = __import__("time").perf_counter()
        text = self.stt.transcribe(audio, self.settings.audio.sample_rate)
        self._emit("metrics", {"stt_seconds": __import__("time").perf_counter() - started})
        if not text:
            print("Não entendi. Pode repetir?")
            self._emit("error", {"message": "Não entendi. Pode repetir?"})
            self._set_listen_state("idle")
            return
        print(f"Você: {text}")
        self._emit("user", {"text": text})
        self._speak_reply(text)

    def _speak_reply(self, user_text: str) -> None:
        cancel_event = Event()
        self._interrupt.clear()
        self.segmenter.reset()
        self.echo_guard.reset()
        self.vad.reset()
        self._barge_hits = 0
        self._emit("state", {"state": "speaking"})
        print(f"{self.assistant.personality.name}: ", end="", flush=True)
        interrupted = False
        assembled: list[str] = []
        reply_started = __import__("time").perf_counter()
        try:
            for event in self.assistant.stream_reply(user_text, cancel_event=cancel_event):
                if self._interrupt.is_set():
                    cancel_event.set()
                    interrupted = True
                    break
                if event.content:
                    assembled.append(event.content)
                    print(event.content, end="", flush=True)
                    self._emit("assistant_delta", {"text": "".join(assembled)})
                    for segment in self.segmenter.push(event.content):
                        if not self._play_segment(segment, cancel_event):
                            interrupted = True
                            break
                if interrupted:
                    break
            if not interrupted:
                for segment in self.segmenter.flush():
                    if not self._play_segment(segment, cancel_event):
                        interrupted = True
                        break
        finally:
            print()
            self.vad.reset()
            self.collector.reset()
            self._barge_hits = 0
            if interrupted:
                print("Interrompido. Pode falar.")
                self._emit("interrupted", {})
            else:
                self._emit("metrics", {"llm_seconds": __import__("time").perf_counter() - reply_started})
                self._emit("assistant_done", {"text": "".join(assembled).strip()})

    def _play_segment(self, text: str, cancel_event: Event) -> bool:
        audio, sample_rate = self.tts.synthesize(text)
        if audio.size == 0:
            return True
        reference = self.player.to_reference(audio, sample_rate, self.settings.audio.sample_rate)
        self.echo_guard.push_playback(reference)
        return self._play_interruptible(audio, sample_rate, cancel_event)

    def _play_interruptible(
        self,
        audio: np.ndarray,
        sample_rate: int,
        cancel_event: Event,
    ) -> bool:
        samples = np.asarray(audio, dtype=np.float32).reshape(-1)
        chunk_size = max(1, int(sample_rate * self.settings.audio.playback_chunk_ms / 1000))
        import sounddevice as sd

        with sd.OutputStream(
            samplerate=sample_rate,
            channels=1,
            dtype="float32",
            device=self.settings.audio.output_device,
        ) as stream:
            for start in range(0, samples.size, chunk_size):
                if cancel_event.is_set() or self._stop.is_set() or self._interrupt.is_set():
                    return False
                piece = samples[start : start + chunk_size] * self.settings.tts.volume
                stream.write(piece)
                self.echo_guard.push_playback(
                    self.player.to_reference(piece, sample_rate, self.settings.audio.sample_rate)
                )
                self._emit(
                    "level",
                    {"rms": float(np.sqrt(np.mean(np.square(piece)))) if piece.size else 0.0},
                )
                if self._detect_barge_in():
                    cancel_event.set()
                    self.player.stop()
                    return False
        return True

    def _detect_barge_in(self) -> bool:
        if not self._mic_enabled.is_set() or not self.settings.vad.barge_in_enabled:
            return False
        triggered = False
        while True:
            chunk = self.capture.read(timeout=0.0)
            if chunk is None:
                break
            if self.echo_guard.is_echo(chunk):
                self._barge_hits = 0
                continue
            if self.vad.is_speech(chunk, self.settings.vad.barge_in_threshold):
                self._barge_hits += 1
                self.collector.push(chunk, True)
                if self._barge_hits >= self.settings.vad.barge_in_chunks:
                    triggered = True
            else:
                self._barge_hits = 0
        return triggered

    def _set_listen_state(self, state: str) -> None:
        if self._listen_state == state:
            return
        self._listen_state = state
        self._emit("state", {"state": state})

    def _emit(self, kind: str, payload: dict) -> None:
        if self.on_event is not None:
            self.on_event(kind, payload)
