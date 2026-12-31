"""Conversation history and long-term memory persistence."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.engine import Engine

from core.memory.embeddings import blob_to_vector, cosine_similarity, embed_text, vector_to_blob


@dataclass(frozen=True)
class MemoryRecord:
    id: int
    kind: str
    content: str
    source: str | None
    score: float = 0.0


class MemoryStore:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def start_conversation(self) -> int:
        with self.engine.begin() as connection:
            result = connection.execute(text("INSERT INTO conversations DEFAULT VALUES"))
            return int(result.lastrowid)

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        with self.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO messages(conversation_id, role, content) "
                    "VALUES (:conversation_id, :role, :content)"
                ),
                {"conversation_id": conversation_id, "role": role, "content": content.strip()},
            )

    def recent_history(self, limit: int = 40) -> list[tuple[str, str]]:
        with self.engine.begin() as connection:
            rows = connection.execute(
                text(
                    "SELECT role, content FROM messages "
                    "ORDER BY id DESC LIMIT :limit"
                ),
                {"limit": limit},
            ).all()
        return [(str(role), str(content)) for role, content in reversed(rows)]

    def upsert_memory(self, content: str, kind: str = "fact", source: str | None = None) -> int | None:
        cleaned = " ".join(content.split()).strip()
        if len(cleaned) < 4:
            return None
        normalized = cleaned.lower()
        embedding = vector_to_blob(embed_text(cleaned))
        with self.engine.begin() as connection:
            existing = connection.execute(
                text("SELECT id FROM memories WHERE normalized = :normalized"),
                {"normalized": normalized},
            ).scalar()
            if existing is not None:
                connection.execute(
                    text(
                        "UPDATE memories SET content = :content, kind = :kind, source = :source, "
                        "updated_at = CURRENT_TIMESTAMP, embedding = :embedding WHERE id = :id"
                    ),
                    {
                        "content": cleaned,
                        "kind": kind,
                        "source": source,
                        "embedding": embedding,
                        "id": int(existing),
                    },
                )
                return int(existing)
            result = connection.execute(
                text(
                    "INSERT INTO memories(kind, content, normalized, source, embedding) "
                    "VALUES (:kind, :content, :normalized, :source, :embedding)"
                ),
                {
                    "kind": kind,
                    "content": cleaned,
                    "normalized": normalized,
                    "source": source,
                    "embedding": embedding,
                },
            )
            return int(result.lastrowid)

    def has_similar(self, content: str, threshold: float = 0.8) -> bool:
        return any(record.score >= threshold for record in self._search_semantic(content, limit=1))

    def list_memories(self) -> list[MemoryRecord]:
        with self.engine.begin() as connection:
            rows = connection.execute(
                text("SELECT id, kind, content, source FROM memories ORDER BY updated_at DESC")
            ).all()
        return [
            MemoryRecord(id=int(row.id), kind=str(row.kind), content=str(row.content), source=row.source)
            for row in rows
        ]

    def delete_memory(self, memory_id: int) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("DELETE FROM memories WHERE id = :id"), {"id": memory_id})

    def clear_memories(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("DELETE FROM memories"))

    def search(self, query: str, limit: int = 6) -> list[MemoryRecord]:
        query = query.strip()
        if not query:
            return []
        textual = self._search_text(query, limit=limit * 2)
        semantic = self._search_semantic(query, limit=limit * 2)
        merged: dict[int, MemoryRecord] = {}
        for record in textual + semantic:
            current = merged.get(record.id)
            if current is None or record.score > current.score:
                merged[record.id] = record
        ranked = sorted(merged.values(), key=lambda item: item.score, reverse=True)
        return ranked[:limit]

    def _search_text(self, query: str, limit: int) -> list[MemoryRecord]:
        tokens = [part for part in query.replace('"', " ").split() if len(part) > 2]
        safe = " OR ".join(tokens)
        if not safe:
            return []
        with self.engine.begin() as connection:
            try:
                rows = connection.execute(
                    text(
                        "SELECT m.id, m.kind, m.content, m.source "
                        "FROM memories_fts f JOIN memories m ON m.id = f.rowid "
                        "WHERE memories_fts MATCH :query LIMIT :limit"
                    ),
                    {"query": safe, "limit": limit},
                ).all()
            except Exception:
                rows = connection.execute(
                    text(
                        "SELECT id, kind, content, source FROM memories "
                        "WHERE content LIKE :query LIMIT :limit"
                    ),
                    {"query": f"%{query}%", "limit": limit},
                ).all()
        return [
            MemoryRecord(
                id=int(row.id),
                kind=str(row.kind),
                content=str(row.content),
                source=row.source,
                score=0.55,
            )
            for row in rows
        ]

    def _search_semantic(self, query: str, limit: int) -> list[MemoryRecord]:
        probe = embed_text(query)
        with self.engine.begin() as connection:
            rows = connection.execute(
                text("SELECT id, kind, content, source, embedding FROM memories")
            ).all()
        scored: list[MemoryRecord] = []
        for row in rows:
            score = cosine_similarity(probe, blob_to_vector(row.embedding))
            if score < 0.08:
                continue
            scored.append(
                MemoryRecord(
                    id=int(row.id),
                    kind=str(row.kind),
                    content=str(row.content),
                    source=row.source,
                    score=score,
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]
