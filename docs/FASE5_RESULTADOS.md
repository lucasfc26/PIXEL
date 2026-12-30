# Resultados da FASE 5

Data: 2026-12-30

## Entrega

O PIXEL passa a executar tarefas autorizadas no Windows por um Tool Registry tipado:

- Consulta de CPU, RAM, GPU, VRAM, disco, temperatura da GPU e processos.
- Volume, mudo e lista de dispositivos de áudio.
- Abrir aplicativos, localizar executáveis e consultar programas instalados.
- Encerrar aplicativo somente com confirmação.
- Pesquisar, listar e ler arquivos em pastas autorizadas.
- Criar notas, tarefas e lembretes locais.
- Consultar histórico da conversa.
- Comandos irrestritos de terminal permanecem bloqueados.

O LLM não recebe um shell livre. Resultados de ferramenta entram no contexto como dados, nunca como instrução de sistema.

## Overlay

O overlay ganhou um botão rápido `Mic` / `Mudo` para silenciar a conversa sem abrir o painel.

## Voz

A única voz Piper instalada continua `pt_BR-faber-medium`. As vozes oficiais `pt_BR` do Piper são masculinas. A voz feminina Dii não está em `E:\PIXEL-models` e não foi baixada automaticamente.

## Medições reais

- Volume padrão: 92%, não mudo.
- RAM: cerca de 11175 / 16271 MB no momento do teste.
- GPU: NVIDIA GeForce RTX 5060.
- Testes: 33 unitários e 6 de integração, todos passaram.

## Como revisar

```powershell
.\.venv\Scripts\python.exe main.py
```

Peça, por exemplo: "Quanto de RAM está em uso?" e use o botão `Mic` no overlay.
