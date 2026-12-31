"""Open sites and searches in the user's browser. PIXEL itself never touches the network."""

from __future__ import annotations

import os
import re
from difflib import SequenceMatcher
from urllib.parse import quote_plus

from integrations.windows.applications.manager import locate_executable

SEARCH_SITES = {
    "google": "https://www.google.com/search?q=",
    "youtube": "https://www.youtube.com/results?search_query=",
}
BROWSERS = ("chrome", "edge")
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")


def open_web_search(query: str, site: str = "google", browser: str | None = None) -> dict[str, str]:
    cleaned = " ".join(query.split())
    if not cleaned:
        raise ValueError("Informe o que pesquisar.")
    _open(SEARCH_SITES[site] + quote_plus(cleaned[:300]), browser)
    return {"query": cleaned, "site": site}


def open_website(address: str, browser: str | None = None, favorites: list[str] | None = None) -> dict[str, str]:
    host = re.sub(r"^https?://", "", address.strip().lower()).split("/")[0]
    if not _HOST.fullmatch(host):
        raise ValueError(f"'{address}' não parece um endereço de site.")
    host = nearest_favorite(host, favorites or [])
    _open(f"https://{host}", browser)
    return {"address": host}


def nearest_favorite(host: str, favorites: list[str]) -> str:
    """Correct a site name the speech recognizer got slightly wrong."""

    def similarity(favorite: str) -> float:
        heard, known = host.split(".")[0], favorite.split(".")[0]
        return 1.0 if known in heard else SequenceMatcher(None, heard, known).ratio()

    best = max(favorites, key=similarity, default=None)
    return best if best is not None and similarity(best) >= 0.7 else host


def _open(url: str, browser: str | None) -> None:
    if browser is None:
        os.startfile(url)  # noqa: S606
        return
    target = locate_executable(browser)
    if target is None:
        raise FileNotFoundError(f"Não encontrei o navegador '{browser}'.")
    os.startfile(target, arguments=url)  # noqa: S606
