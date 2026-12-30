# Roadmap do PIXEL

Status atualizado em 2026-12-30.

## FASE 0 — Discovery e planejamento

Status: **concluída e aprovada**

- [x] Analisar o ambiente
- [x] Verificar Python
- [x] Verificar GPU
- [x] Verificar CUDA e drivers
- [x] Verificar Ollama
- [x] Verificar microfone
- [x] Definir dependências
- [x] Definir arquitetura
- [x] Criar documentação inicial
- [x] Criar ROADMAP.md
- [x] Criar checklist de implementação

Entregável: projeto inicial documentado.

## FASE 1 — LLM local

Status: **concluída, aguardando revisão**

- [x] Configurar Ollama
- [x] Instalar modelo principal, com autorização
- [x] Implementar cliente
- [x] Implementar streaming
- [x] Criar personalidade
- [x] Implementar contexto básico
- [x] Criar interface provisória de texto
- [x] Testar latência
- [x] Medir consumo de RAM, VRAM e velocidade

Entregável: conversar por texto com PIXEL completamente offline.

## FASE 2 — Speech engine

Status: **não iniciada**

- [ ] Captura de microfone
- [ ] VAD
- [ ] STT
- [ ] TTS
- [ ] Filas de áudio
- [ ] Streaming de voz
- [ ] Cancelamento
- [ ] Interrupção
- [ ] Testes de eco

## FASE 3 — Desktop overlay

Status: **não iniciada**

## FASE 4 — Memory engine

Status: **não iniciada**

## FASE 5 — Windows tools

Status: **não iniciada**

## FASE 6 — Experiência final

Status: **não iniciada**

## Futuro — PIXEL Skills

Status: **reservado**

Módulos independentes em `core/skills/` para ampliar tarefas sem reescrever o núcleo.

## Checklist de implementação

1. Revisar e aprovar a arquitetura da FASE 0.
2. Inicializar Git e manter modelos fora do repositório.
3. Instalar Ollama e o modelo principal somente com autorização.
4. Implementar FASE 1 e medir RAM, VRAM e latência.
5. Seguir voz, overlay, memória e automações em fases separadas.
6. Fazer revisão de estabilidade e empacotamento.
7. Commit ao concluir cada fase, quando solicitado.
