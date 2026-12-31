import pytest

from core.tools.intent import confirmation_reply, direct_intent, looks_like_tool_request


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Fecha a calculadora.", ("close_application", {"name": "calculadora"})),
        ("Feche a calculadora, por favor", ("close_application", {"name": "calculadora"})),
        ("Peixe a calculadora", ("close_application", {"name": "calculadora"})),
        ("Não abre, fecha a calculadora", ("close_application", {"name": "calculadora"})),
        ("Abre o crome", ("open_application", {"name": "chrome"})),
        ("Abre o navegador Chrome pra mim", ("open_application", {"name": "chrome"})),
        ("Abre o Edge", ("open_application", {"name": "edge"})),
        ("Abre o navegador", ("open_application", {"name": "navegador"})),
        ("Aumenta o volume", ("change_volume", {"delta": 10})),
        ("Coloca o volume em 40", ("set_volume", {"percent": 40})),
        ("Tira do mudo", ("mute_audio", {"muted": False})),
        ("Muda pra voz do paulista", ("set_voice", {"name": "paulista"})),
        ("Pixel, muda pra Marina", ("set_voice", {"name": "marina"})),
        ("Troca a voz do Faber pela do Bruno", ("set_voice", {"name": "bruno"})),
        ("Usa a voz da Júlia.", ("set_voice", {"name": "julia"})),
        ("Coloca a voz do Santa aí", ("set_voice", {"name": "santa"})),
        ("Bota a voz feminina quatro", ("set_voice", {"name": "marina"})),
        ("Coloca a voz masculina", ("set_voice", {"name": "paulista"})),
        ("Mude a voz para o feminino.", ("set_voice", {"name": "julia"})),
        ("Me lembra de comprar pão amanhã.", ("add_reminder", {"text": "comprar pão amanhã"})),
        ("Abre o padocalima.com.br", ("open_website", {"address": "padocalima.com.br"})),
        ("Abre meu navegador e entra no padokalima.com.br", ("open_website", {"address": "padokalima.com.br"})),
        ("agora pesquisa aí o melhor site do mundo, padocalima.com.br", ("open_website", {"address": "padocalima.com.br"})),
        ("o padocarima.com.br", ("open_website", {"address": "padocarima.com.br"})),
        ("Entra no uol ponto com ponto br no Edge", ("open_website", {"address": "uol.com.br", "browser": "edge"})),
        ("Muda o microfone padrão pro USB ao invés do outro", ("set_audio_device", {"kind": "microfone", "name": "usb"})),
        ("Pixel, troca o fone pra Baseus", ("set_audio_device", {"kind": "fone", "name": "baseus"})),
        ("Pesquisa receita de pão no Google", ("web_search", {"query": "receita de pão", "site": "google"})),
        ("Procura no YouTube música do Djavan", ("web_search", {"query": "música do Djavan", "site": "youtube"})),
        ("Pesquisa pra mim sobre buracos negros.", ("web_search", {"query": "buracos negros", "site": "google"})),
    ],
)
def test_clear_commands_map_to_the_right_tool(text: str, expected: tuple[str, dict]) -> None:
    assert direct_intent(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Eles fizeram um churrasco ontem",
        "Meus amigos vieram aqui e jogaram bola",
        "Que programa você recomenda pra hoje?",
        "Me conta uma coisa sombria",
        "Quanto custa memória RAM hoje?",
        "Me lembra de quando a gente era criança",
        "Eu vi ontem no g1.com.br que vai chover bastante",
        "Quero um microfone novo de aniversário, sabia que a minha irmã ganhou um",
        "Não abre a calculadora",
        "Não fecha o Chrome",
        "Essa voz feminina é muito feia",
        "Quero ligar pra Marina mais tarde",
        "O Bruno mudou de emprego e a Júlia vai mudar de casa também",
        "Como abrir o Chrome mais rápido?",
        "A pesquisa da faculdade foi chata",
        "Procura o arquivo do contrato",
        "Abre a calculadora e o Chrome",
    ],
)
def test_conversation_does_not_trigger_actions(text: str) -> None:
    assert direct_intent(text) is None


def test_small_talk_skips_the_tool_round() -> None:
    assert not looks_like_tool_request("Eles fizeram um churrasco ontem")
    assert not looks_like_tool_request("Me conta uma coisa sombria")
    assert looks_like_tool_request("Anota aí que amanhã tem reunião")


def test_confirmation_accepts_natural_speech() -> None:
    for text in ("Sim.", "Pode.", "Pode fechar", "Claro, pode sim.", "Isso, fecha aí"):
        assert confirmation_reply(text) == "yes", text
    for text in ("Não.", "Não pode fechar", "Cancela.", "Esquece isso"):
        assert confirmation_reply(text) == "no", text
    for text in ("Sim, mas me conta outra coisa antes", "Tá bom de sal", "Você pode me ajudar?", "Não fechou não."):
        assert confirmation_reply(text) is None, text
