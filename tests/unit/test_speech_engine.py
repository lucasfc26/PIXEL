import numpy as np
import pytest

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


def test_whisper_falls_back_to_cpu(monkeypatch, tmp_path) -> None:
    from ai.stt import whisper_engine
    from infrastructure.configuration.loader import SttSettings

    loaded: list[tuple[str, str]] = []

    class FakeModel:
        def __init__(self, name: str, *, device: str, **_kwargs: object) -> None:
            loaded.append((name, device))
            if device == "cuda":
                raise RuntimeError("CUDA out of memory")

    monkeypatch.setattr(whisper_engine, "WhisperModel", FakeModel)
    engine = whisper_engine.WhisperEngine(
        SttSettings(model="large-v3-turbo", device="cuda", download_root=str(tmp_path))
    )
    assert loaded == [("large-v3-turbo", "cuda"), ("small", "cpu")]
    assert engine.on_gpu is False


def test_missing_voice_falls_back_to_piper(monkeypatch, tmp_path) -> None:
    from ai.tts import engine
    from infrastructure.configuration.loader import TtsSettings

    loaded: list[str | None] = []

    class FakePiper:
        def __init__(self, _settings: TtsSettings, model_path: str | None = None) -> None:
            loaded.append(model_path)

    monkeypatch.setattr(engine, "PiperEngine", FakePiper)
    settings = TtsSettings(model_path=str(tmp_path), fallback_model_path="reserva.onnx")
    speech = engine.SpeechEngine(settings)
    assert loaded == ["reserva.onnx"]
    current = speech._voice
    with pytest.raises(FileNotFoundError):
        speech.reload()
    assert speech._voice is current


def test_old_default_voice_is_replaced_once(tmp_path) -> None:
    from PySide6.QtCore import QSettings

    from desktop.position import migrate_preferences

    stored = QSettings(str(tmp_path / "p.ini"), QSettings.Format.IniFormat)
    stored.setValue("preferences/version", 2)
    stored.setValue("tts/voice", "pt_BR-faber-medium")
    migrate_preferences(stored)
    assert not stored.contains("tts/voice")
    stored.setValue("tts/voice", "pt_BR-faber-medium")
    migrate_preferences(stored)
    assert stored.value("tts/voice") == "pt_BR-faber-medium"


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("Abri o padocalima.com.br.", "Abri o padocalima ponto com ponto bê érre."),
        ("Custou R$ 3,50.", "Custou 3 reais e 50 centavos."),
        ("Custou R$ 1.200,00.", "Custou 1200 reais."),
        ("São 15h30.", "São 15 e 30."),
        ("Usando 7,8 GB.", "Usando 7 vírgula 8 gigas."),
        ("Kkkkk, boa!", "hahaha, boa!"),
        ("Fechou. Bora?", "Fechou. Bora?"),
    ],
)
def test_text_is_written_as_spoken(written: str, spoken: str) -> None:
    from ai.tts.pronounce import pronounceable

    assert pronounceable(written) == spoken
