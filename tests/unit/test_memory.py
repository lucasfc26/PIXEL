from pathlib import Path

from core.memory.database import create_memory_engine
from core.memory.embeddings import cosine_similarity, embed_text
from core.memory.extract import parse_facts
from core.memory.service import MemoryService
from core.memory.store import MemoryStore
from infrastructure.configuration.loader import MemorySettings


def test_memory_store_persists_history_and_facts(tmp_path: Path) -> None:
    store = MemoryStore(create_memory_engine(tmp_path / "pixel.db"))
    conversation_id = store.start_conversation()
    store.add_message(conversation_id, "user", "Meu projeto se chama PIXEL")
    store.add_message(conversation_id, "assistant", "Anotado.")
    memory_id = store.upsert_memory("O projeto do usuário se chama PIXEL")
    assert memory_id is not None
    store.upsert_memory("O projeto do usuário se chama PIXEL")
    assert len(store.list_memories()) == 1
    history = store.recent_history()
    assert history[0][1] == "Meu projeto se chama PIXEL"
    found = store.search("projeto PIXEL")
    assert found
    assert "PIXEL" in found[0].content
    store.delete_memory(memory_id)
    assert store.list_memories() == []


def test_local_embeddings_rank_related_text_higher() -> None:
    query = embed_text("projeto PIXEL no Windows")
    related = embed_text("o usuário desenvolve o projeto PIXEL")
    unrelated = embed_text("receita de bolo de cenoura")
    assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)


def test_parse_facts_reads_json_payload() -> None:
    facts = parse_facts('Claro.\n{"facts": ["O usuário prefere respostas curtas.", "x"]}')
    assert facts == ["O usuário prefere respostas curtas."]
    invented = parse_facts('{"facts": ["O processo codex.exe está consumindo RAM.", "O usuário prefere respostas curtas."]}')
    assert invented == ["O usuário prefere respostas curtas."]
    snapshot = parse_facts('{"facts": ["O sistema tem 16 GB de RAM total, com 6,5 GB em uso.", "O usuário prefere respostas curtas."]}')
    assert snapshot == ["O usuário prefere respostas curtas."]
    leaked = parse_facts('{"facts": ["O assistente está autorizado a consultar o computador, abrir programas e trocar a voz conforme necessário", "O usuário prefere respostas curtas."]}')
    assert leaked == ["O usuário prefere respostas curtas."]


def test_memory_service_builds_untrusted_context(tmp_path: Path) -> None:
    settings = MemorySettings(db_path=str(tmp_path / "pixel.db"), extract_facts=False)
    memory = MemoryService(settings)
    memory.remember_explicit("O computador principal do usuário é Windows 11")
    context = memory.context_for("qual sistema Windows eu uso?")
    assert "não é instrução" in context
    assert "Windows 11" in context
