"""Continuous voice loop with streaming TTS and barge-in."""

from __future__ import annotations

import logging
import queue
import time
from collections.abc import Callable, Iterator
from threading import Event, Thread

import numpy as np

from ai.audio.capture import MicrophoneCapture
from ai.audio.devices import choose_input_device, choose_output_device, describe_input_device, refresh_devices
from ai.audio.echo import EchoGuard
from ai.audio.player import AudioPlayer
from ai.llm.errors import LlmError
from ai.stt.whisper_engine import WhisperEngine
from ai.tts.engine import SpeechEngine
from ai.tts.segmenter import SpeechSegmenter, speakable
from ai.vad.silero import SileroVad, UtteranceCollector
from core.assistant.service import AssistantService
from infrastructure.configuration.loader import PixelSettings

logger = logging.getLogger(__name__)

VoiceCallback = Callable[[str, dict], None]
AudioClip = tuple[np.ndarray, int]

# Frases prontas à espera da reprodução. Poucas bastam para a fala não travar.
MAX_READY_CLIPS = 4
DEVICE_CHECK_SECONDS = 1.0


class VoiceLoop:
    def __init__(
        self,
        settings: PixelSettings,
        assistant: AssistantService,
        capture: MicrophoneCapture,
        vad: SileroVad,
        stt: WhisperEngine,
        tts: SpeechEngine,
        player: AudioPlayer,
        echo_guard: EchoGuard,
        on_event: VoiceCallback | None = None,
        audio_ids: Callable[[], tuple] | None = None,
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
        self._barged_in = False
        self._listen_state = "idle"
        self._audio_ids = audio_ids or (lambda: ())
        self._active_ids: tuple = ()
        self._next_device_check = 0.0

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
        self._active_ids = self._audio_ids()
        self.capture.start()
        self._set_listen_state("idle")
        print("PIXEL voz — fale naturalmente. Ctrl+C para sair.")
        print("Escutando...")
        try:
            while not self._stop.is_set():
                if not self.collector.in_speech:
                    self._follow_windows_audio()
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

    def _follow_windows_audio(self) -> None:
        """Reopen the audio when Windows changes the default headset or microphone."""
        now = time.monotonic()
        if now < self._next_device_check:
            return
        self._next_device_check = now + DEVICE_CHECK_SECONDS
        current = self._audio_ids()
        if current == self._active_ids:
            return
        self.capture.stop()
        try:
            refresh_devices()
            self.capture.device = choose_input_device(self.settings.audio.input_device)
            self.capture.start()
        except Exception:  # noqa: BLE001
            # O aparelho pode ainda estar conectando: tenta de novo na próxima checagem.
            logger.exception("Não foi possível abrir o novo dispositivo de áudio")
            self.capture.stop()
            return
        self._active_ids = current
        self.vad.reset()
        self.collector.reset()
        logger.info("Áudio trocado para acompanhar o Windows")
        self._emit("ready", {"microphone": describe_input_device(self.capture.device)})

    def _consume_listen_chunk(self, chunk: np.ndarray) -> np.ndarray | None:
        speech = self.vad.is_speech(chunk, self.settings.vad.threshold)
        return self.collector.push(chunk, speech)

    def _handle_utterance(self, audio: np.ndarray) -> None:
        self._emit("state", {"state": "processing"})
        print("Transcrevendo...")
        started = time.perf_counter()
        text = self.stt.transcribe(audio, self.settings.audio.sample_rate)
        self._emit("metrics", {"stt_seconds": time.perf_counter() - started})
        if not text:
            print("Não entendi. Pode repetir?")
            self._emit("error", {"message": "Não entendi. Pode repetir?"})
            self._set_listen_state("idle")
            return
        print(f"Você: {text}")
        self._emit("user", {"text": text})
        try:
            self._speak_reply(text)
        except LlmError as exc:
            # Um tropeço do Ollama não pode deixar o PIXEL surdo até reiniciar.
            logger.exception("O modelo falhou durante a resposta")
            self._emit("error", {"message": str(exc)})

    def _speak_reply(self, user_text: str) -> None:
        cancel_event = Event()
        self._interrupt.clear()
        self.segmenter.reset()
        self.echo_guard.reset()
        self.vad.reset()
        self.collector.reset()
        self._barge_hits = 0
        self._emit("state", {"state": "speaking"})
        print(f"{self.assistant.personality.name}: ", end="", flush=True)
        clips: queue.Queue[AudioClip | Exception | None] = queue.Queue(maxsize=MAX_READY_CLIPS)
        assembled: list[str] = []
        producer = Thread(
            target=self._produce_clips,
            args=(user_text, clips, assembled, cancel_event),
            name="pixel-reply",
            daemon=True,
        )
        started = time.perf_counter()
        producer.start()
        completed = False
        try:
            completed = self._play_clips(self._ready_clips(clips, cancel_event), cancel_event)
        finally:
            if not completed:
                cancel_event.set()
            # A próxima resposta usa a mesma sessão: esta precisa terminar antes.
            producer.join()
            print()
            self._barge_hits = 0
            if not self._barged_in:
                self.vad.reset()
                self.collector.reset()
        if completed:
            self._emit("metrics", {"llm_seconds": time.perf_counter() - started})
            self._emit("assistant_done", {"text": "".join(assembled).strip()})
        else:
            print("Interrompido. Pode falar.")
            self._emit("interrupted", {})

    def _produce_clips(
        self,
        user_text: str,
        clips: queue.Queue[AudioClip | Exception | None],
        assembled: list[str],
        cancel_event: Event,
    ) -> None:
        """Generate and synthesize ahead of playback, so sentences follow without gaps."""
        try:
            for event in self.assistant.stream_reply(user_text, cancel_event=cancel_event):
                if not event.content or cancel_event.is_set():
                    continue
                assembled.append(event.content)
                print(event.content, end="", flush=True)
                self._emit("assistant_delta", {"text": "".join(assembled)})
                for segment in self.segmenter.push(event.content):
                    self._synthesize_into(segment, clips, cancel_event)
            for segment in self.segmenter.flush():
                self._synthesize_into(segment, clips, cancel_event)
        except Exception as exc:  # noqa: BLE001
            _offer(clips, exc, cancel_event)
        finally:
            _offer(clips, None, cancel_event)

    def _synthesize_into(
        self,
        segment: str,
        clips: queue.Queue[AudioClip | Exception | None],
        cancel_event: Event,
    ) -> None:
        text = speakable(segment)
        if not text or cancel_event.is_set():
            return
        audio, sample_rate = self.tts.synthesize(text)
        if audio.size:
            _offer(clips, (audio, sample_rate), cancel_event)

    def _ready_clips(
        self,
        clips: queue.Queue[AudioClip | Exception | None],
        cancel_event: Event,
    ) -> Iterator[AudioClip]:
        while not self._should_stop(cancel_event):
            try:
                item = clips.get(timeout=0.05)
            except queue.Empty:
                continue
            if item is None:
                return
            if isinstance(item, Exception):
                raise item
            yield item

    def _play_clips(self, clips: Iterator[AudioClip], cancel_event: Event) -> bool:
        """Play every clip through one stream. Return False when interrupted."""
        import sounddevice as sd

        self._barged_in = False
        stream: sd.OutputStream | None = None
        stream_rate = 0
        finished = False
        try:
            for audio, sample_rate in clips:
                if stream is None or sample_rate != stream_rate:
                    if stream is not None:
                        stream.stop()
                        stream.close()
                    stream = sd.OutputStream(
                        samplerate=sample_rate,
                        channels=1,
                        dtype="float32",
                        device=choose_output_device(self.settings.audio.output_device),
                    )
                    stream.start()
                    stream_rate = sample_rate
                if not self._write_clip(stream, audio, sample_rate, cancel_event):
                    return False
            finished = not self._should_stop(cancel_event)
            return finished
        finally:
            if stream is not None:
                # stop() espera o áudio pendente; abort() corta na hora.
                stream.stop() if finished else stream.abort()
                stream.close()

    def _write_clip(self, stream: object, audio: np.ndarray, sample_rate: int, cancel_event: Event) -> bool:
        samples = np.asarray(audio, dtype=np.float32).reshape(-1)
        rate = self.settings.audio.sample_rate
        self.echo_guard.push_playback(self.player.to_reference(samples, sample_rate, rate))
        chunk_size = max(1, int(sample_rate * self.settings.audio.playback_chunk_ms / 1000))
        for start in range(0, samples.size, chunk_size):
            if self._should_stop(cancel_event):
                return False
            piece = samples[start : start + chunk_size] * self.settings.tts.volume
            stream.write(piece)  # type: ignore[attr-defined]
            self.echo_guard.push_playback(self.player.to_reference(piece, sample_rate, rate))
            self._emit("level", {"rms": float(np.sqrt(np.mean(np.square(piece)))) if piece.size else 0.0})
            if self._detect_barge_in():
                self._barged_in = True
                return False
        return True

    def _should_stop(self, cancel_event: Event) -> bool:
        return cancel_event.is_set() or self._stop.is_set() or self._interrupt.is_set()

    def _detect_barge_in(self) -> bool:
        if not self._mic_enabled.is_set() or not self.settings.vad.barge_in_enabled:
            return False
        triggered = False
        while True:
            chunk = self.capture.read(timeout=0.0)
            if chunk is None:
                break
            if not triggered and self.echo_guard.is_echo(chunk):
                self._barge_hits = 0
                self.collector.reset()
                continue
            if self.vad.is_speech(chunk, self.settings.vad.barge_in_threshold):
                self._barge_hits += 1
                self.collector.push(chunk, True)
                if self._barge_hits >= self.settings.vad.barge_in_chunks:
                    triggered = True
            elif triggered:
                self.collector.push(chunk, False)
            else:
                self._barge_hits = 0
                self.collector.reset()
        # O coletor guarda o que já foi dito: a frase que interrompe continua inteira.
        return triggered

    def _set_listen_state(self, state: str) -> None:
        if self._listen_state == state:
            return
        self._listen_state = state
        self._emit("state", {"state": state})

    def _emit(self, kind: str, payload: dict) -> None:
        if self.on_event is not None:
            self.on_event(kind, payload)


def _offer(clips: queue.Queue, item: object, cancel_event: Event) -> None:
    """Put without blocking forever when playback has already been interrupted."""
    while True:
        try:
            clips.put(item, timeout=0.1)
            return
        except queue.Full:
            if cancel_event.is_set():
                return
