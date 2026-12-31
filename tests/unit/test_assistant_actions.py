from collections.abc import Iterator
from pathlib import Path

import pytest

from ai.llm.client import ChatMessage, ChatResult, StreamEvent
from core.assistant.service import AssistantService
from core.memory.extract import is_durable_fact, may_contain_fact
from core.memory.service import MemoryService
from core.personality.loader import PersonalityProfile
from core.tools import catalog
from core.tools.catalog import build_default_registry
from core.tools.speech import UNABLE
from infrastructure.configuration.loader import MemorySettings, load_settings
from integrations.windows.applications import manager
from integrations.windows.audio.endpoints import Endpoint, match_endpoint
from integrations.windows.browser import nearest_favorite


class ScriptedClient:
    def __init__(self, tool_calls: list[dict] | None = None) -> None:
        self.tool_calls = tool_calls or []
        self.tool_rounds = 0
        self.answer = "conversa"

    def chat_once(self, messages: list[ChatMessage], *, tools=None) -> ChatResult:
        self.tool_rounds += 1
        calls, self.tool_calls = self.tool_calls, []
        return ChatResult(text="", model="fake", tool_calls=calls)

    def stream_chat(self, messages: list[ChatMessage], cancel_event=None) -> Iterator[StreamEvent]:
        yield StreamEvent(content=self.answer, done=True, result=ChatResult(text=self.answer, model="fake"))


def _assistant(client: ScriptedClient) -> AssistantService:
    personality = PersonalityProfile("PIXEL", "pt-BR", "natural", "low", "playful", "adaptive", "Você é o PIXEL.")
    return AssistantService(load_settings(), personality, client, tools=build_default_registry())  # type: ignore[arg-type]


@pytest.fixture
def closed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    names: list[str] = []
    monkeypatch.setattr(catalog, "close_application", lambda name: names.append(name) or {"name": name, "closed": []})
    return names


def test_clear_order_closes_without_asking(closed: list[str]) -> None:
    assert _assistant(ScriptedClient()).reply("Fecha a calculadora.").text == "Fechei a calculadora."
    assert closed == ["calculadora"]


def test_pronoun_closes_the_last_app(closed: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(catalog, "open_application", lambda name: {"opened": name})
    assistant = _assistant(ScriptedClient())
    assistant.reply("Abre a calculadora")
    assert assistant.reply("Tá, agora fecha ela pra mim.").text == "Fechei a calculadora."
    assert closed == ["calculadora"]


@pytest.mark.parametrize("lie", ["Tá, vou abrir o site aí pra você. Ele é ótimo.", "Fechada a calculadora, Mestre."])
def test_unproven_action_is_not_spoken(lie: str) -> None:
    client = ScriptedClient()
    client.answer = lie
    assert _assistant(client).reply("Deu problema aí, hein?").text == UNABLE


def test_ordinary_sentences_pass_the_guard() -> None:
    client = ScriptedClient()
    client.answer = "Rapaz, que história. Quer que eu abra alguma coisa?"
    assert _assistant(client).reply("Caí da cadeira").text == client.answer


def test_misheard_site_uses_the_favorite() -> None:
    favorites = ["padocalima.com.br"]
    for heard in ("padokalima.com.br", "padocalimao.com.br", "padocarima.com.br", "padoclima.com.br", "padocalimapadocalima.com.br"):
        assert nearest_favorite(heard, favorites) == favorites[0], heard
    assert nearest_favorite("uol.com.br", favorites) == "uol.com.br"


def test_device_match_asks_when_ambiguous() -> None:
    devices = [Endpoint("1", "Fones (usb audio game)"), Endpoint("2", "Headset (usb audio voice)"), Endpoint("3", "Baseus")]
    assert match_endpoint(devices, "basius").id == "3"
    assert match_endpoint(devices, "usb game").id == "1"
    with pytest.raises(LookupError):
        match_endpoint(devices, "usb")


def test_misheard_close_asks_then_closes(closed: list[str]) -> None:
    assistant = _assistant(ScriptedClient())
    assert assistant.reply("Peixe a calculadora.").text == "Fecho a calculadora, Mestre?"
    assert closed == []
    assert assistant.reply("Sim.").text == "Fechei a calculadora."
    assert closed == ["calculadora"]


def test_old_question_is_not_confirmed_later(closed: list[str]) -> None:
    assistant = _assistant(ScriptedClient())
    assistant.reply("Peixe a calculadora.")
    assistant.reply("Me conta uma piada")
    assistant.reply("Sim.")
    assert closed == []


def test_failed_action_is_not_reported_as_done(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(name: str) -> dict:
        raise FileNotFoundError("Não encontrei o aplicativo 'chrome'.")

    monkeypatch.setattr(catalog, "open_application", fail)
    text = _assistant(ScriptedClient()).reply("Abre o Chrome").text
    assert "Não encontrei" in text
    assert "abri" not in text.lower()


def test_small_talk_uses_a_single_generation() -> None:
    client = ScriptedClient()
    assert _assistant(client).reply("Eles fizeram um churrasco ontem").text == "conversa"
    assert client.tool_rounds == 0


def test_model_cannot_search_the_web_uninvited(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(catalog, "open_web_search", lambda query, site, browser: opened.append(query) or {})
    call = {"function": {"name": "web_search", "arguments": {"query": "segredo"}}}
    _assistant(ScriptedClient([call])).reply("Meu computador anda esquisito")
    assert opened == []


def test_app_match_ignores_updaters(tmp_path: Path) -> None:
    for name in ("MicrosoftEdgeUpdate.exe", "Edge Update.exe", "Microsoft Edge.lnk", "Knowledge.exe"):
        (tmp_path / name).touch()
    assert manager._best_match([tmp_path], "edge") == str(tmp_path / "Microsoft Edge.lnk")


def test_window_match_is_exact() -> None:
    store = {"hwnd": 1, "title": "Calculadora", "process": "ApplicationFrameHost.exe"}
    other = {"hwnd": 2, "title": "Fotos", "process": "ApplicationFrameHost.exe"}
    names = manager.PROCESS_NAMES["calculadora"]
    assert manager._window_matches(store, "calculadora", names)
    assert not manager._window_matches(other, "calculadora", names)
    assert not manager._window_matches({"hwnd": 3, "title": "x", "process": "explorer.exe"}, "explorer", {"explorer.exe"})


def test_memory_filters_readings_and_small_talk(tmp_path: Path) -> None:
    assert not is_durable_fact("A CPU está operando a 19,4% de uso.")
    assert not is_durable_fact("Há 30.5 GB livres no disco.")
    assert is_durable_fact("O usuário trabalha com Unity.")
    assert may_contain_fact("eu trabalho com jogos em Unity")
    assert not may_contain_fact("Agora sim, porra!")
    memory = MemoryService(MemorySettings(db_path=str(tmp_path / "pixel.db"), extract_facts=False))
    memory.store.upsert_memory("A CPU está em 15.0%.")
    memory.remember_explicit("O usuário quer ser chamado de Mestre.")
    context = memory.context_for("como está a CPU?")
    assert "Mestre" in context
    assert "15.0%" not in context
