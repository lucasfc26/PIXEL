"""Authorized local file access for PIXEL tools."""

from __future__ import annotations

from pathlib import Path

from infrastructure.configuration.loader import PROJECT_ROOT

TEXT_SUFFIXES = {".txt", ".md", ".json", ".yaml", ".yml", ".csv", ".log", ".py", ".toml"}
BLOCKED_NAMES = {".env", "credentials.json", "secrets.json"}
MAX_READ_BYTES = 32_768


def authorized_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Documents",
        home / "Desktop",
        home / "Downloads",
        home / "Documentos",
        home / "Área de Trabalho",
        PROJECT_ROOT / "data",
        PROJECT_ROOT / "docs",
    ]
    return [path.resolve() for path in roots if path.exists()]


def resolve_authorized(path_text: str) -> Path:
    raw = Path(path_text).expanduser()
    candidate = raw if raw.is_absolute() else (Path.home() / raw)
    resolved = candidate.resolve()
    if resolved.name.lower() in BLOCKED_NAMES or resolved.suffix.lower() == ".env":
        raise PermissionError("Acesso a credenciais está bloqueado.")
    for root in authorized_roots():
        try:
            resolved.relative_to(root)
            return resolved
        except ValueError:
            continue
    raise PermissionError("Esse caminho está fora das pastas autorizadas.")


def list_directory(path_text: str, limit: int = 40) -> list[dict[str, object]]:
    target = resolve_authorized(path_text)
    if not target.is_dir():
        raise NotADirectoryError(f"'{target}' não é uma pasta.")
    items: list[dict[str, object]] = []
    for child in sorted(target.iterdir(), key=lambda item: item.name.lower()):
        items.append(
            {
                "name": child.name,
                "path": str(child),
                "directory": child.is_dir(),
            }
        )
        if len(items) >= max(1, min(limit, 80)):
            break
    return items


def search_files(query: str, limit: int = 20) -> list[dict[str, str]]:
    needle = query.strip().lower()
    if len(needle) < 2:
        raise ValueError("A busca precisa de pelo menos 2 caracteres.")
    found: list[dict[str, str]] = []
    for root in authorized_roots():
        for path in root.rglob("*"):
            if needle not in path.name.lower():
                continue
            found.append({"name": path.name, "path": str(path)})
            if len(found) >= max(1, min(limit, 40)):
                return found
    return found


def read_text_file(path_text: str) -> dict[str, str]:
    target = resolve_authorized(path_text)
    if not target.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {target}")
    if target.suffix.lower() not in TEXT_SUFFIXES:
        raise PermissionError("Só leio arquivos de texto autorizados.")
    data = target.read_bytes()[:MAX_READ_BYTES]
    return {"path": str(target), "content": data.decode("utf-8", errors="replace")}


def create_note(title: str, content: str) -> dict[str, str]:
    notes_dir = PROJECT_ROOT / "data" / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    safe = "".join(char if char.isalnum() or char in {"-", "_", " "} else "_" for char in title).strip()
    filename = (safe or "nota").replace(" ", "_")[:60] + ".md"
    path = notes_dir / filename
    path.write_text(f"# {title.strip() or 'Nota'}\n\n{content.strip()}\n", encoding="utf-8")
    return {"path": str(path), "title": title}


def organize_file(source: str, destination: str) -> dict[str, str]:
    origin = resolve_authorized(source)
    target = resolve_authorized(destination)
    if not origin.exists():
        raise FileNotFoundError(f"Origem não encontrada: {origin}")
    if target.exists() and target.is_dir():
        target = target / origin.name
    target.parent.mkdir(parents=True, exist_ok=True)
    origin.replace(target)
    return {"from": str(origin), "to": str(target)}
