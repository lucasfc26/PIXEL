"""Split streaming LLM text into speakable segments."""

from __future__ import annotations

import re

_BOUNDARY = re.compile(r"([.!?…]+|\n+)")


_MARKUP = re.compile(r"[*_`#>~|]+")
_SYMBOLS = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+")


def speakable(text: str) -> str:
    """Drop markdown and emoji, which the voice would read or stumble on."""
    return " ".join(_SYMBOLS.sub(" ", _MARKUP.sub("", text)).split())


class SpeechSegmenter:
    def __init__(self, max_chars: int = 180, min_chars: int = 24) -> None:
        self.max_chars = max_chars
        self.min_chars = min_chars
        self._buffer = ""

    def reset(self) -> None:
        self._buffer = ""

    def push(self, text: str) -> list[str]:
        self._buffer += text
        return self._extract(flush=False)

    def flush(self) -> list[str]:
        return self._extract(flush=True)

    def _extract(self, flush: bool) -> list[str]:
        ready: list[str] = []
        while True:
            match = _BOUNDARY.search(self._buffer)
            if match and match.end() >= self.min_chars:
                piece = self._buffer[: match.end()].strip()
                self._buffer = self._buffer[match.end() :]
                if piece:
                    ready.append(piece)
                continue
            if len(self._buffer) >= self.max_chars:
                split_at = self._buffer.rfind(" ", 0, self.max_chars)
                if split_at < self.min_chars:
                    split_at = self.max_chars
                piece = self._buffer[:split_at].strip()
                self._buffer = self._buffer[split_at:].lstrip()
                if piece:
                    ready.append(piece)
                continue
            break
        if flush and self._buffer.strip():
            ready.append(self._buffer.strip())
            self._buffer = ""
        return ready
