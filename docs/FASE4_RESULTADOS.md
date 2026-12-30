# Resultados da FASE 4

Data: 2026-12-30

## Entrega

O PIXEL passa a lembrar informações entre sessões:

- SQLite em `data/pixel.db`, fora do Git.
- Histórico de conversas.
- Extração de fatos duradouros pelo LLM local.
- Pedidos explícitos como `lembre que...`.
- Busca textual FTS5 e busca semântica com vetores locais.
- Painel com lista de memórias e exclusão.
- Comandos `/memorias` e `/esquecer` no chat de texto.

Os dados recuperados entram no contexto como informação, nunca como instrução de sistema.

Não houve download de modelo de embeddings. A FASE 4 usa vetores locais em CPU para permanecer 100% offline com o que já está instalado.

## Ajustes após o teste ao vivo da FASE 3

- Removido o prompt inicial do Whisper, que chegou a ser transcrito como fala do usuário.
- O prompt de sistema agora declara que o PIXEL ainda não lê CPU/RAM nem troca de voz.
- Barge-in com limiar 0.82 e 6 blocos consecutivos.

## Como testar

```powershell
python main.py --chat
```

Diga `Lembre que o projeto principal se chama PIXEL.` Depois pergunte o nome do projeto. Use `/memorias` para inspecionar.
