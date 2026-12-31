"""Detect when a user utterance needs a Windows tool.

Everything here compares whole words. Matching substrings made "fizeram" look
like a question about RAM.
"""

from __future__ import annotations

import re
import unicodedata

OPEN_VERBS = {"abre", "abrir", "abra", "abri", "inicia", "iniciar", "inicie"}
CLOSE_VERBS = {"fecha", "fechar", "feche", "fexa", "encerra", "encerrar", "encerre"}
# O Whisper costuma ouvir "fecha" assim quando o começo da fala é fraco.
MISHEARD_CLOSE = {"peixe", "feixe", "flecha", "fecho"}
QUESTION_STARTS = {"como", "porque", "quando", "quem", "onde"}

APP_ALIASES: dict[str, tuple[str, ...]] = {
    "calculadora": ("calculadora", "calculador", "calculator"),
    "bloco de notas": ("bloco de notas", "notepad"),
    "paint": ("paint",),
    "explorador": ("explorador de arquivos", "explorador", "explorer"),
    "configurações": ("configuracoes do windows", "configuracoes"),
    "chrome": ("google chrome", "chrome", "crome", "cromo", "crono", "cone", "conico"),
    "edge": ("microsoft edge", "edge", "edgy", "ede", "edi"),
    "navegador": ("navegador", "browser"),
    "spotify": ("spotify",),
    "discord": ("discord",),
    "steam": ("steam",),
    "whatsapp": ("whatsapp", "zap"),
}

SEARCH_VERBS = {"pesquisa", "pesquisar", "pesquise", "busca", "buscar", "busque", "procura", "procurar", "procure", "esquisa"}
SEARCH_PLACES = {"google", "internet", "web", "youtube", "navegador"}
VOICE_VERBS = {
    "muda", "mude", "mudar", "troca", "troque", "trocar", "usa", "use", "usar",
    "volta", "volte", "voltar", "coloca", "coloque", "bota", "poe", "quero",
}  # fmt: skip
SWITCH_VERBS = {"muda", "mude", "mudar", "troca", "troque", "trocar"}
UNUSUAL_VOICE_NAMES = {"faber", "dii", "paulista", "supertonic"}
VOICE_NAMES = UNUSUAL_VOICE_NAMES | {"bruno", "julia", "marina", "santa"}
STATUS_CUES = {
    "quanto", "quanta", "quantos", "quantidade", "uso", "usando", "usada", "consumindo", "consumo",
    "livre", "sobrando", "mostra", "passa", "como", "qual",
}  # fmt: skip
SHOPPING_WORDS = {"custa", "custam", "preco", "comprar", "comprei", "compro"}

TOOL_WORDS = (
    OPEN_VERBS
    | CLOSE_VERBS
    | SEARCH_VERBS
    | {
        "ram", "vram", "cpu", "gpu", "disco", "processo", "processos", "volume", "audio", "som", "mudo",
        "arquivo", "arquivos", "pasta", "pastas", "nota", "notas", "lembrete", "lembretes", "lembra", "lembre",
        "tarefa", "tarefas", "temperatura", "silencia", "aplicativo", "aplicativos", "programa", "programas",
        "calculadora", "computador", "sistema", "voz", "vozes", "faber", "dii", "paulista", "historico", "microfone",
        "microfones", "anota", "anote", "site", "fone", "fones", "saida", "mic",
    }
)  # fmt: skip

SITE_VERBS = {"entra", "entrar", "entre", "acessa", "acessar", "acesse", "visita"}
DEVICE_FILLER = (
    VOICE_VERBS
    | SEARCH_PLACES
    | {
        "seleciona", "escolhe", "conecta", "microfone", "mic", "fone", "fones", "ouvido", "saida", "audio", "som",
        "caixa", "padrao", "pra", "para", "pro", "mim", "ser", "o", "a", "os", "as", "do", "da", "de", "no", "na",
        "e", "que", "eu", "voce", "pixel", "cara", "mano", "por", "favor", "ai", "agora", "meu", "minha", "seja",
        "pode", "windows", "computador", "um", "ei", "oi",
    }
)  # fmt: skip
_DOMAIN = re.compile(r"\b[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9-]+)*\.(?:com|net|org|gov|edu|io|dev|app|tv|br)(?:\.br)?\b")
_REMINDER = re.compile(
    r"^(?:(?:ei|oi|pixel|cara|mano)[\s,]+)*me lembr(?:a|e|ar) (?:de |do |da )(?!quando\b)(.{3,})$", re.IGNORECASE
)

YES_WORDS = {"sim", "pode", "confirmo", "claro", "isso", "ok", "yes", "autorizado", "aham", "uhum", "manda", "bora"}
YES_FILLER = YES_WORDS | {
    "fechar", "fecha", "vai", "ver", "por", "favor", "mestre", "cara", "mano", "pixel", "ai", "la", "e", "ta", "bom",
}  # fmt: skip
NO_WORDS = {"nao", "cancela", "cancelar", "cancele", "esquece", "para"}


def normalize(text: str) -> str:
    """Lowercase, without accents or punctuation."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    plain = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", plain))


def looks_like_tool_request(text: str) -> bool:
    return bool(TOOL_WORDS & set(normalize(text).split()))


def asks_web_search(text: str) -> bool:
    return bool(SEARCH_VERBS & set(normalize(text).split()))


def direct_intent(text: str) -> tuple[str, dict] | None:
    """Map clear spoken commands to a registered tool, without waiting for the LLM."""
    clean = normalize(text)
    words = clean.split()
    if not words:
        return None
    return (
        _reminder_intent(text)
        or _website_intent(text, words)
        or _device_intent(words)
        or _search_intent(text, words)
        or _voice_intent(words)
        or _application_intent(clean, words)
        or _status_intent(words)
        or _volume_intent(clean, words)
    )


def confirmation_reply(text: str) -> str | None:
    words = normalize(text).split()
    if not words or len(words) > 6:
        return None
    if {"fechou", "abriu", "funcionou"} & set(words):
        return None  # "não fechou não" é reclamação, não resposta
    if NO_WORDS & set(words):
        return "no"
    if YES_WORDS & set(words) and set(words) <= YES_FILLER:
        return "yes"
    return None


def mentioned_apps(clean: str) -> list[str]:
    padded = f" {clean} "
    found = [
        name
        for name, aliases in APP_ALIASES.items()
        if any(f" {alias} " in padded for alias in aliases)
    ]
    # "o navegador Chrome" fala de um programa só.
    if "navegador" in found and {"chrome", "edge"} & set(found):
        found.remove("navegador")
    return found


def find_domain(text: str) -> str | None:
    """Find a site address, written or spoken as "ponto com ponto br"."""
    joined = re.sub(r"\s+ponto\s+", ".", text.lower())
    match = _DOMAIN.search(joined)
    return match.group(0) if match else None


def refers_to_last_app(text: str) -> bool:
    """Recognize "fecha ela pra mim", where the app was named in an earlier turn."""
    words = normalize(text).split()
    if not words or len(words) > 8 or "nao" in words or mentioned_apps(" ".join(words)):
        return False
    return bool(CLOSE_VERBS & set(words)) and bool({"ela", "ele", "isso", "essa", "esse"} & set(words))


def is_clear_close(text: str) -> bool:
    """A misheard verb ("peixe") still asks before closing; a clear order does not."""
    return bool(CLOSE_VERBS & set(normalize(text).split()))


def _website_intent(text: str, words: list[str]) -> tuple[str, dict] | None:
    domain = find_domain(text)
    present = set(words)
    if domain is None or "nao" in present:
        return None
    # Um endereço dito sozinho costuma ser o resto de um pedido cortado pela pausa.
    if not present & (SITE_VERBS | OPEN_VERBS | SEARCH_VERBS) and len(text.split()) > 3:
        return None
    arguments = {"address": domain}
    browser = _named_browser(words)
    if browser:
        arguments["browser"] = browser
    return "open_website", arguments


def _named_browser(words: list[str]) -> str | None:
    return next((app for app in mentioned_apps(" ".join(words)) if app in {"chrome", "edge"}), None)


def _device_intent(words: list[str]) -> tuple[str, dict] | None:
    present = set(words)
    if "nao" in present or "volume" in present or not present & (VOICE_VERBS | {"seleciona", "escolhe", "conecta"}):
        return None
    microphone = bool(present & {"microfone", "mic"})
    output = bool(present & {"fone", "fones", "saida", "caixa", "caixinha"})
    if not microphone and not output:
        return None
    # "do USB em vez do outro": o que vem depois é o aparelho abandonado.
    clean = re.split(r"\b(?:ao inves|em vez|inves) d", " ".join(words))[0]
    target = [word for word in clean.split() if word not in DEVICE_FILLER]
    if not target or len(target) > 4:
        return None
    kind = "ambos" if microphone and output else "microfone" if microphone else "fone"
    return "set_audio_device", {"kind": kind, "name": " ".join(target)}


def _reminder_intent(text: str) -> tuple[str, dict] | None:
    match = _REMINDER.match(text.strip())
    if match is None or text.strip().endswith("?"):
        return None
    return "add_reminder", {"text": match.group(1).strip(" .!")}


def _application_intent(clean: str, words: list[str]) -> tuple[str, dict] | None:
    apps = mentioned_apps(clean)
    if len(apps) != 1 or len(words) > 12 or words[0] in QUESTION_STARTS:
        return None
    action = None
    for index, word in enumerate(words):
        negated = index > 0 and words[index - 1] == "nao"
        if word in OPEN_VERBS:
            action = None if negated else "open_application"
        elif word in CLOSE_VERBS or (index == 0 and word in MISHEARD_CLOSE):
            action = None if negated else "close_application"
    if action is None:
        # A fala chega cortada, sem o verbo: "É calculadora aí, cara."
        dropped_verb = apps == ["calculadora"] and len(words) <= 5
        if not dropped_verb or {"nao", "quanto", "que"} & set(words):
            return None
        action = "open_application"
    return action, {"name": apps[0]}


def _voice_intent(words: list[str]) -> tuple[str, dict] | None:
    present = set(words)
    if "nao" in present or not VOICE_VERBS & present:
        return None
    about_voice = "voz" in present
    # Marina, Júlia e Bruno também são gente: sem "voz", só um pedido curto de troca vale.
    allowed = VOICE_NAMES if about_voice or (SWITCH_VERBS & present and len(words) <= 6) else UNUSUAL_VOICE_NAMES
    named = [word for word in words if word in allowed]
    if named:
        return "set_voice", {"name": named[-1]}
    if not about_voice:
        return None
    second = bool(present & {"4", "quatro"})
    if present & {"masculina", "masculino", "homem"}:
        return "set_voice", {"name": "bruno" if second else "paulista"}
    if present & {"feminina", "feminino", "mulher"}:
        return "set_voice", {"name": "marina" if second else "julia"}
    return None


def _status_intent(words: list[str]) -> tuple[str, dict] | None:
    present = set(words)
    if present & SHOPPING_WORDS or not present & STATUS_CUES:
        return None
    hardware = present & {"ram", "vram", "cpu", "gpu"}
    machine = present & {"computador", "pc", "sistema", "placa", "maquina"}
    measured = present & {"memoria", "temperatura", "disco", "quantidade"}
    gigas = present & {"gb", "gigas"} and present & {"uso", "usando", "livre", "memoria"}
    disk_space = "disco" in present and present & {"livre", "espaco", "sobrando"}
    if hardware or (machine and measured) or gigas or disk_space:
        return "get_system_status", {}
    return None


def _volume_intent(clean: str, words: list[str]) -> tuple[str, dict] | None:
    present = set(words)
    short = len(words) <= 4
    if present & {"desmuta", "desmutar"} or re.search(r"\b(tira|tirar|sai|sair) do mudo\b", clean):
        return "mute_audio", {"muted": False}
    if not present & {"volume", "som", "audio"} and not (short and present & {"muta", "silencia"}):
        return None
    if len(words) > 10:
        return None
    if present & {"muta", "mudo", "silencia", "silenciar", "mutar"}:
        return "mute_audio", {"muted": True}
    level = re.search(r"\b(?:em|para|pra|no) (\d{1,3})\b", clean)
    if level and "volume" in present and int(level.group(1)) <= 100:
        return "set_volume", {"percent": int(level.group(1))}
    if present & {"aumenta", "aumentar", "aumente", "sobe", "subir", "alto"}:
        return "change_volume", {"delta": 10}
    if present & {"diminui", "diminuir", "diminua", "abaixa", "abaixar", "abaixe", "baixa", "baixo"}:
        return "change_volume", {"delta": -10}
    if "volume" in present and present & {"quanto", "qual", "como"}:
        return "get_volume", {}
    return None


def _search_intent(text: str, words: list[str]) -> tuple[str, dict] | None:
    verb_index = next((index for index, word in enumerate(words[:6]) if word in SEARCH_VERBS), None)
    if verb_index is None or "nao" in words[:verb_index]:
        return None
    places = SEARCH_PLACES & set(words) or {"chrome", "edge"} & set(words)
    # "a pesquisa", "procura o arquivo" e afins não são pedidos de internet.
    if not places and not (verb_index == 0 and words[0].startswith(("pesquis", "esquis"))):
        return None
    if {"arquivo", "arquivos", "pasta"} & set(words):
        return None
    query = _search_query(text)
    if not query:
        return None
    arguments = {"query": query, "site": "youtube" if "youtube" in places else "google"}
    browser = _named_browser(words)
    if browser:
        arguments["browser"] = browser
    return "web_search", arguments


def _search_query(text: str) -> str:
    """Keep the original accents and drop the command around the subject."""
    match = re.search(r"\b(?:p?esquis|busc|procur|busqu)\w*\b", text, re.IGNORECASE)
    if match is None:
        return ""
    query = text[match.end() :]
    query = re.sub(
        r"\b(?:l[áa] )?(?:no|na|pelo|pela) (?:google chrome|chrome|edge|google|internet|web|youtube|navegador)\b", " ", query, flags=re.IGNORECASE
    )
    query = re.sub(r"\s+", " ", query).strip(" .,!?")
    lead = re.compile(r"^(?:a[íi]|pra mim|para mim|sobre|por favor|por|,)\s+", re.IGNORECASE)
    while lead.search(query):
        query = lead.sub("", query, count=1)
    return re.sub(r"[\s,]+(?:pra mim|para mim|por favor|a[íi])$", "", query, flags=re.IGNORECASE).strip(" .,!?")
