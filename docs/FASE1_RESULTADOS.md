# Resultados da FASE 1

Data: 2026-12-30

## Runtime

- Ollama 0.40.26 instalado
- Modelos em `E:\PIXEL-models`
- Tag local: `qwen2.5:7b-instruct-q4_K_M` (`845dbda0ea48`, 4.7 GB)
- Processador: 100% GPU
- Contexto: 4096

## Medições reais

Prompt: `Responda em uma frase: o que é o PIXEL?`

### Modelo já carregado

- Tempo total: 0.50 s
- Primeiro token: 0.035 s
- Velocidade: 66.99 tokens/s
- VRAM: 5910 MB → 5884 MB de 8151 MB
- RAM do sistema: 11266 MB → 11304 MB de 16271 MB

### Carga fria

- Tempo total: 3.77 s
- Primeiro token: 3.366 s
- Velocidade: 72.54 tokens/s
- VRAM: 1264 MB → 5932 MB de 8151 MB
- RAM do sistema: 10550 MB → 11331 MB de 16271 MB

A carga fria ficou um pouco acima da meta inicial de 2–3 s para o primeiro token. Com o modelo residente, a resposta começa bem abaixo dessa meta.

## Conversa

Dois turnos offline:

1. Usuário informou o nome de teste `Atlas`. O PIXEL cumprimentou usando esse nome.
2. Ao perguntar o nome, o PIXEL respondeu `Atlas`.

## Testes

`pytest`: 12 testes aprovados, incluindo o teste ao vivo com Ollama.
