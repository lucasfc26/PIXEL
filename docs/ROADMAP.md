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

Status: **concluída**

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

Status: **concluída**

- [x] Captura de microfone
- [x] VAD
- [x] STT
- [x] TTS
- [x] Filas de áudio
- [x] Streaming de voz
- [x] Cancelamento
- [x] Interrupção
- [x] Testes de eco

## FASE 3 — Desktop overlay

Status: **concluída**

- [x] Aplicativo PySide6
- [x] Overlay
- [x] Animações
- [x] Estados
- [x] Histórico visual
- [x] Atalhos
- [x] System tray
- [x] Configurações iniciais

Entregável: assistente residente no Windows.

## FASE 4 — Memory engine

Status: **concluída**

- [x] SQLite
- [x] Histórico
- [x] Extração de fatos
- [x] Embeddings locais
- [x] Recuperação semântica
- [x] Memória persistente
- [x] Gerenciamento

Entregável: PIXEL com memória entre sessões.

## FASE 5 — Windows tools

Status: **concluída**

- [x] Registry
- [x] Permissões
- [x] Aplicativos
- [x] Sistema
- [x] Áudio
- [x] Arquivos
- [x] Produtividade

Entregável: PIXEL executando tarefas autorizadas.

## FASE 6 — Experiência final

Status: **concluída, aguardando revisão**

Revisão 0.6.5: vozes Supertonic e Kokoro com troca pelo nome, baixador de modelos e primeiro pacote público.

Revisão 0.6.4: escuta na placa de vídeo, sites, troca de fone e microfone por voz e fim das ações inventadas.

Correções da revisão 0.6.3: comandos por palavra inteira, fechar programas, confirmação falada, escuta sem corte, fala contínua, personalidade mais solta e memória filtrada.

Correções da revisão: ferramentas em todo turno útil, RAM real mesmo com fala truncada, troca verdadeira entre Faber e Dii, e memória sem medições inventadas.

- [x] Refinamento visual
- [x] Otimização
- [x] Configurações completas
- [x] Inicialização automática
- [x] Diagnóstico
- [x] Testes de estabilidade
- [x] Empacotamento
- [x] Executável Windows
- [x] Instalador

Entregável: PIXEL pronto para utilização diária.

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
7. Commit ao concluir cada fase.
