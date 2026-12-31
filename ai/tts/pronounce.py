"""Write out what the Supertonic voice misreads: sites, prices, decimals and laughter."""

from __future__ import annotations

import re

_SITE = re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|gov|edu|io|dev|app|tv|br)(?:\.br)?\b", re.IGNORECASE)
_PRICE = re.compile(r"R\$\s*(\d+(?:\.\d{3})*)(?:,(\d{2}))?")
_CLOCK = re.compile(r"\b(\d{1,2})[h:](\d{2})\b")
_DECIMAL = re.compile(r"\b(\d+),(\d+)\b")
_LAUGH = re.compile(r"\bk{3,}\b", re.IGNORECASE)


def pronounceable(text: str) -> str:
    text = _SITE.sub(lambda match: _spell_site(match.group(0)), text)
    text = _PRICE.sub(_spell_price, text)
    text = _CLOCK.sub(lambda match: f"{int(match[1])} e {int(match[2])}" if int(match[2]) else f"{int(match[1])} horas", text)
    text = _DECIMAL.sub(r"\1 vírgula \2", text)
    text = re.sub(r"\bGB\b", "gigas", text)
    return _LAUGH.sub("hahaha", text)


def _spell_site(site: str) -> str:
    return " ponto ".join("bê érre" if part.lower() == "br" else part for part in site.split("."))


def _spell_price(match: re.Match[str]) -> str:
    whole = match[1].replace(".", "")
    spoken = f"{whole} {'real' if whole == '1' else 'reais'}"
    return f"{spoken} e {int(match[2])} centavos" if match[2] and int(match[2]) else spoken
