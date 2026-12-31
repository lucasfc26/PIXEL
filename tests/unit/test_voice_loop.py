import time
from collections.abc import Iterator

import numpy as np
import pytest

from ai.llm.client import StreamEvent
from ai.llm.errors import LlmError
from ai.tts.segmenter import speakable
from ai.vad.silero import UtteranceCollector
from core.orchestration.voice_loop import VoiceLoop
from infrastructure.configuration.loader import load_settings

RATE = 16000
CHUNK = 512


class FakeStream:
    log: list[tuple[str, float]] = []

    def __init__(self, **_kwargs: object) -> None:
        FakeStream.log.append(("open", time.perf_counter()))

    def start(self) -> None: ...

    def write(self, piece: np.ndarray) -> None:
        FakeStream.log.append(("write", time.perf_counter()))
        time.sleep(piece.size / RATE)

    def stop(self) -> None: ...

    def abort(self) -> None:
        FakeStream.log.append(("abort", time.perf_counter()))

    def close(self) -> None: ...


class FakeAssistant:
    class personality:
        name = "PIXEL"

    def __init__(self, sentences: list[str], error: Exception | None = None) -> None:
        self.sentences = sentences
        self.error = error
        self.finished = False

    def stream_reply(self, _text: str, cancel_event=None) -> Iterator[StreamEvent]:
        for sentence in self.sentences:
            yield StreamEvent(content=sentence, done=False)
        if self.error is not None:
            raise self.error
        self.finished = True


class FakeTts:
    def synthesize(self, _text: str) -> tuple[np.ndarray, int]:
        time.sleep(0.1)
        return np.full(RATE // 4, 0.2, dtype=np.float32), RATE


class FakeCapture:
    def __init__(self, chunks: list[np.ndarray] | None = None) -> None:
        self.chunks = chunks or []

    def read(self, timeout: float = 0.0) -> np.ndarray | None:
        return self.chunks.pop(0) if self.chunks else None

    def stop(self) -> None: ...


class FakeVad:
    def is_speech(self, chunk: np.ndarray, _threshold: float | None = None) -> bool:
        return bool(np.max(np.abs(chunk)) > 0.1)

    def reset(self) -> None: ...


class FakeEcho:
    def reset(self) -> None: ...

    def push_playback(self, _samples: np.ndarray) -> None: ...

    def is_echo(self, _chunk: np.ndarray) -> bool:
        return False


class FakePlayer:
    def to_reference(self, audio: np.ndarray, *_rates: int) -> np.ndarray:
        return audio

    def stop(self) -> None: ...


class FakeStt:
    def transcribe(self, *_args: object) -> str:
        return "oi"


def _loop(monkeypatch, assistant: FakeAssistant, chunks=None) -> tuple[VoiceLoop, list[tuple[str, dict]]]:
    import sounddevice

    FakeStream.log = []
    monkeypatch.setattr(sounddevice, "OutputStream", FakeStream)
    events: list[tuple[str, dict]] = []
    loop = VoiceLoop(
        load_settings(), assistant, FakeCapture(chunks), FakeVad(), FakeStt(), FakeTts(), FakePlayer(), FakeEcho(),
        on_event=lambda kind, payload: events.append((kind, payload)),
    )  # type: ignore[arg-type]  # fmt: skip
    return loop, events


def test_sentences_play_without_waiting_for_synthesis(monkeypatch: pytest.MonkeyPatch) -> None:
    sentences = [f"Esta é a frase de número {index} do teste. " for index in range(4)]
    assistant = FakeAssistant(sentences)
    loop, events = _loop(monkeypatch, assistant)
    loop._speak_reply("oi")
    writes = [moment for kind, moment in FakeStream.log if kind == "write"]
    gaps = [later - earlier for earlier, later in zip(writes, writes[1:])]
    assert [kind for kind, _ in FakeStream.log].count("open") == 1
    assert max(gaps) < 0.09  # a síntese leva 0.1 s; antes ela aparecia inteira entre as frases
    assert assistant.finished
    assert events[-1][0] == "assistant_done"


def test_barge_in_keeps_what_the_user_already_said(monkeypatch: pytest.MonkeyPatch) -> None:
    speech = [np.full(CHUNK, 0.5, dtype=np.float32) for _ in range(8)]
    loop, events = _loop(monkeypatch, FakeAssistant(["Uma frase longa para ser interrompida. "] * 6), speech)
    loop._speak_reply("oi")
    assert events[-1][0] == "interrupted"
    assert ("abort" in [kind for kind, _ in FakeStream.log])
    assert loop.collector.in_speech
    assert loop.collector._speech_samples == 8 * CHUNK


def test_model_failure_does_not_escape_the_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    loop, events = _loop(monkeypatch, FakeAssistant([], error=LlmError("caiu")))
    loop._handle_utterance(np.ones(CHUNK, dtype=np.float32))
    assert ("error", {"message": "caiu"}) in events


def test_collector_keeps_the_start_of_the_word() -> None:
    collector = UtteranceCollector(sample_rate=RATE, min_speech_ms=32, end_silence_ms=64, pre_roll_ms=96)
    for level in (0.01, 0.02, 0.03, 0.04):
        assert collector.push(np.full(CHUNK, level, dtype=np.float32), False) is None
    collector.push(np.full(CHUNK, 0.5, dtype=np.float32), True)
    collector.push(np.zeros(CHUNK, dtype=np.float32), False)
    audio = collector.push(np.zeros(CHUNK, dtype=np.float32), False)
    assert audio is not None
    assert audio[0] == pytest.approx(0.02)
    assert audio.size == 6 * CHUNK


def test_speakable_drops_markup_and_emoji() -> None:
    assert speakable("**Oi**, Mestre! 😄") == "Oi, Mestre!"
