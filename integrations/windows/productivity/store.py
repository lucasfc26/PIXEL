"""Local notes, tasks and reminders stored under data/."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from infrastructure.configuration.loader import PROJECT_ROOT

DATA_DIR = PROJECT_ROOT / "data"
TASKS_PATH = DATA_DIR / "tasks.json"
REMINDERS_PATH = DATA_DIR / "reminders.json"


def _load(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, list) else []


def _save(path: Path, items: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def list_tasks() -> list[dict[str, object]]:
    return _load(TASKS_PATH)


def add_task(title: str) -> dict[str, object]:
    items = list_tasks()
    item = {
        "id": len(items) + 1,
        "title": title.strip(),
        "done": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    items.append(item)
    _save(TASKS_PATH, items)
    return item


def list_reminders() -> list[dict[str, object]]:
    return _load(REMINDERS_PATH)


def add_reminder(text: str, when: str = "") -> dict[str, object]:
    items = list_reminders()
    item = {
        "id": len(items) + 1,
        "text": text.strip(),
        "when": when.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    items.append(item)
    _save(REMINDERS_PATH, items)
    return item
