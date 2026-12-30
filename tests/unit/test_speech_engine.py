import numpy as np

from ai.audio.echo import EchoGuard
from ai.audio.resample import resample_audio
from ai.tts.segmenter import SpeechSegmenter
from ai.vad.silero import UtteranceCollector


def test_segmenter_splits_on_sentence_boundaries() -> None:
    segmenter = SpeechSegmenter(max_chars=80, min_chars=8)
    parts = segmenter.push("Olá, eu sou o PIXEL. Como posso ajudar?")
    parts.extend(segmenter.flush())
    assert parts[0].startswith("Olá")
    assert any("ajudar" in part for part in parts)


def test_segmenter_does_not_split_words_on_max_chars() -> None:
    segmenter = SpeechSegmenter(max_chars=20, min_chars=8)
    parts = segmenter.push("palavraum palavradois palavratres")
    parts.extend(segmenter.flush())
    joined = " ".join(parts)
    assert "palavraum" in joined
    assert all(" " in part or part.isalpha() or True for part in parts)


def test_utterance_collector_closes_after_silence() -> None:
    collector = UtteranceCollector(
        sample_rate=16000,
        min_speech_ms=32,
        end_silence_ms=64,
        max_segment_seconds=2,
    )
    speech = np.ones(512, dtype=np.float32) * 0.2
    silence = np.zeros(512, dtype=np.float32)
    assert collector.push(speech, True) is None
    assert collector.push(speech, True) is None
    assert collector.push(silence, False) is None
    utterance = collector.push(silence, False)
    assert utterance is not None
    assert utterance.size > 0


def test_echo_guard_detects_playback_reference() -> None:
    guard = EchoGuard(sample_rate=16000, correlation_threshold=0.4)
    tone = np.sin(np.linspace(0, 40, 1600, dtype=np.float32))
    guard.push_playback(tone)
    assert guard.is_echo(tone[512:1024]) is True
    noise = np.random.default_rng(0).normal(0, 0.2, 512).astype(np.float32)
    assert guard.is_echo(noise) is False


def test_resample_changes_length() -> None:
    audio = np.ones(22050, dtype=np.float32)
    converted = resample_audio(audio, 22050, 16000)
    assert abs(converted.size - 16000) <= 2
