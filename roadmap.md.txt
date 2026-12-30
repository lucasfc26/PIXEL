# PIXEL — PERSONAL LOCAL AI ASSISTANT
## MASTER DEVELOPMENT ROADMAP & IMPLEMENTATION SPECIFICATION

Você é o Software Architect, Senior Python Engineer, AI Engineer, Desktop Application Developer e Technical Product Designer responsável pelo desenvolvimento do PIXEL.

Sua missão é construir um assistente pessoal inteligente, totalmente local, com interação por voz natural, memória persistente, personalidade própria, capacidade de executar tarefas no Windows e uma interface desktop futurista em formato de overlay.

Não construa apenas um chatbot com reconhecimento de voz.

Construa um verdadeiro assistente pessoal residente no computador, que possa permanecer aberto durante todo o dia, conversar naturalmente com o usuário, compreender contexto, lembrar informações e executar ações autorizadas.

O projeto deve ser desenvolvido com qualidade de software profissional, arquitetura modular, código sustentável, testes automatizados e documentação completa.

---

# 1. IDENTIDADE DO PRODUTO

Nome: PIXEL

Significado conceitual: Personal Intelligent eXperience & Everyday Logic.

Categoria: Local AI Personal Desktop Assistant.

Plataforma inicial: Windows 11 64-bit.

Idioma principal: Português brasileiro (pt-BR).

Idiomas futuros: Inglês e espanhol.

Funcionamento: 100% offline.

Conectividade externa: Não necessária. O aplicativo deve funcionar sem depender de APIs, serviços de nuvem, assinaturas ou autenticação externa.

Objetivo principal:

Criar uma experiência semelhante ao ChatGPT Voice, mas executada localmente no computador, com capacidade adicional de controlar o sistema operacional e utilizar memória persistente.

O PIXEL deve possuir uma personalidade natural, amigável, inteligente, descontraída e profissional quando necessário.

Não deve responder de maneira excessivamente robótica, repetitiva ou artificial.

Deve saber conversar informalmente, explicar assuntos técnicos, auxiliar na programação, lembrar projetos e executar tarefas.

O assistente deve ser capaz de manter conversas longas sem perder completamente o contexto.

---

# 2. HARDWARE-ALVO E RESTRIÇÕES

O desenvolvimento deve considerar especificamente o seguinte computador:

- CPU: AMD Ryzen 7 5700X.
- GPU: NVIDIA GeForce RTX 5060.
- VRAM: 8 GB.
- RAM: 16 GB DDR4 3600 MHz.
- Sistema: Windows 11 64-bit.
- Armazenamento: SSD.

Otimização é requisito fundamental.

Não implementar soluções que dependam de modelos enormes ou que mantenham vários modelos pesados simultaneamente na GPU.

Objetivos:

- Consumo reduzido de memória.
- Baixa latência.
- Execução de LLM quantizado.
- Processamento assíncrono.
- Streaming de respostas.
- Baixo consumo quando ocioso.
- Uso eficiente da GPU.
- Evitar carregamento desnecessário de modelos.
- Evitar vazamentos de memória.
- Evitar congelamento da interface.

Não assumir que o hardware consegue executar determinada configuração sem testes.

Implementar monitoramento real de consumo de RAM, VRAM, CPU e GPU.

Criar mecanismos de configuração para reduzir o consumo caso necessário.

---

# 3. STACK TECNOLÓGICA

Utilizar preferencialmente:

## Backend e lógica

- Python 3.12.
- asyncio.
- Pydantic.
- Logging estruturado.
- PyYAML.
- SQLite.
- SQLAlchemy ou acesso SQLite com camada de repositórios bem definida.

## Interface desktop

- PySide6.
- Qt Widgets.
- QPropertyAnimation.
- QPainter para visualizações e efeitos.
- QSystemTrayIcon.
- QSettings ou configuração persistente equivalente.

A interface deve ser nativa, leve e otimizada.

Não utilizar Electron.

Não utilizar navegadores embarcados desnecessariamente.

## LLM

Utilizar Ollama como runtime local de modelos.

Modelo principal inicial:

Qwen 2.5 7B Instruct, quantização Q4_K_M.

Modelo alternativo para computadores com limitações de memória:

Qwen 3.5 4B, desde que uma versão compatível com Ollama seja validada e testada.

Não executar os dois simultaneamente.

O sistema deve permitir trocar o modelo por configuração.

Configuração inicial:

- Contexto: 4096 tokens.
- Um modelo carregado por vez.
- Streaming habilitado.
- Timeout configurável.
- Histórico resumido.
- Controle de tamanho do contexto.
- Detecção de indisponibilidade do runtime.

Atenção: validar nomes e disponibilidade das tags reais dos modelos no Ollama antes de utilizá-las.

Não inventar comandos ou parâmetros incompatíveis com a versão instalada.

## Speech-to-Text

Utilizar Faster-Whisper.

Modelo inicial: Small.

Precisão e desempenho devem ser avaliados no hardware real.

Configuração inicial:

- CPU.
- INT8.
- Idioma: pt.
- VAD integrado ou separado.
- Processamento por segmentos.
- Possibilidade de alterar para outro modelo futuramente.

## Voice Activity Detection

Utilizar Silero VAD.

Responsabilidades:

- Detectar início de fala.
- Detectar fim de fala.
- Identificar silêncio.
- Reduzir processamento desnecessário.
- Separar segmentos de áudio.
- Alimentar o mecanismo de interrupção.

## Text-to-Speech

Utilizar Piper TTS.

O aplicativo deve funcionar completamente offline.

Selecionar uma voz neural de português brasileiro com qualidade natural, verificando a licença e a disponibilidade do modelo.

Implementar:

- Geração de áudio por partes.
- Reprodução assíncrona.
- Controle de volume.
- Cancelamento de reprodução.
- Fila de áudio.
- Interrupção imediata.
- Configuração de velocidade e parâmetros suportados pela voz escolhida.

Não assumir que toda voz Piper oferece os mesmos parâmetros.

## Embeddings e memória

Utilizar inicialmente SQLite e um mecanismo de busca vetorial local.

Avaliar sentence-transformers com um modelo multilíngue leve, como multilingual-e5-small, ou outra alternativa compatível com execução local.

Não adicionar dependências pesadas sem justificativa.

Embeddings devem ser gerados sob demanda ou em segundo plano.

---

# 4. ARQUITETURA DO SISTEMA

Separar o sistema em três responsabilidades principais.

## A. Desktop Application

Responsável por:

- Overlay.
- Interface.
- Animações.
- Atalhos.
- Configurações.
- Histórico visual.
- Estado de áudio.
- Comunicação com o Assistant Core.

## B. Assistant Core

Responsável por:

- Orquestração.
- Conversas.
- Personalidade.
- Contexto.
- Memória.
- Tool calling.
- Gerenciamento de tarefas.
- Permissões.
- Eventos.
- Cancelamento de operações.

## C. AI Runtime

Responsável por:

- Ollama.
- Whisper.
- Piper.
- VAD.
- Gerenciamento dos modelos.
- Monitoramento dos recursos.
- Inicialização e encerramento dos motores.

Os módulos devem possuir interfaces claras.

Utilizar uma arquitetura baseada em eventos para evitar acoplamento excessivo.

A comunicação entre os componentes pode utilizar asyncio e filas assíncronas.

Quando houver processos separados, utilizar comunicação local por IPC ou WebSocket restrito a localhost.

Não abrir portas de rede externas.

Não permitir conexões remotas por padrão.

---

# 5. ESTRUTURA DE DIRETÓRIOS

Criar uma estrutura organizada e extensível:

pixel/
│
├── desktop/
│   ├── app.py
│   ├── overlay/
│   ├── components/
│   ├── animations/
│   ├── windows/
│   ├── tray/
│   └── settings/
│
├── core/
│   ├── assistant/
│   ├── orchestration/
│   ├── conversation/
│   ├── personality/
│   ├── context/
│   ├── memory/
│   ├── events/
│   ├── permissions/
│   └── tools/
│
├── ai/
│   ├── llm/
│   ├── stt/
│   ├── tts/
│   ├── vad/
│   ├── embeddings/
│   └── runtime/
│
├── integrations/
│   └── windows/
│       ├── applications/
│       ├── system/
│       ├── audio/
│       ├── files/
│       ├── processes/
│       └── automation/
│
├── infrastructure/
│   ├── database/
│   ├── repositories/
│   ├── logging/
│   ├── monitoring/
│   └── configuration/
│
├── resources/
│   ├── icons/
│   ├── themes/
│   ├── sounds/
│   └── models/
│
├── data/
├── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── performance/
│
├── docs/
│
├── config/
│   ├── settings.yaml
│   ├── models.yaml
│   ├── personality.yaml
│   └── permissions.yaml
│
├── main.py
├── pyproject.toml
├── README.md
├── CHANGELOG.md
└── .gitignore

Pode ajustar a estrutura quando necessário, mas manter separação de responsabilidades.

Não criar arquivos gigantes contendo todas as funcionalidades.

Não duplicar código.

---

# 6. EXPERIÊNCIA DE VOZ — PRIORIDADE MÁXIMA

A principal experiência do PIXEL deve ser a conversa natural.

O usuário não deve precisar pressionar um botão para cada mensagem.

Implementar um modo de escuta contínua.

Fluxo:

1. Capturar áudio do microfone.
2. Monitorar áudio com VAD.
3. Detectar início da fala.
4. Armazenar áudio temporariamente em memória.
5. Detectar fim da fala.
6. Processar com Faster-Whisper.
7. Encaminhar transcrição ao Assistant Core.
8. Construir contexto.
9. Enviar ao LLM.
10. Receber tokens em streaming.
11. Converter respostas em segmentos de áudio.
12. Reproduzir com Piper.
13. Continuar escutando.

A captura do microfone não deve bloquear a interface.

Utilizar filas assíncronas e buffers com limites.

Implementar controle de silêncio configurável.

Configurações iniciais:

- Silêncio para encerramento da frase: aproximadamente 650 ms.
- Tempo mínimo de fala: aproximadamente 250 ms.
- Tamanho máximo de segmento: configurável.
- Taxa de amostragem: compatível com o motor de áudio e com conversão explícita quando necessária.

Os valores são iniciais e devem ser calibrados.

## Interrupção — BARGE-IN

Funcionalidade obrigatória.

Enquanto PIXEL estiver falando, o usuário poderá interrompê-lo naturalmente.

Ao detectar fala do usuário:

1. Cancelar imediatamente o áudio atual.
2. Cancelar a fila de reprodução restante.
3. Interromper a geração atual, quando possível.
4. Descartar segmentos antigos que ainda não foram reproduzidos.
5. Capturar a nova mensagem.
6. Preservar o contexto relevante.
7. Processar a nova solicitação.

Implementar proteção contra eco acústico.

O PIXEL não pode confundir sua própria voz reproduzida nos alto-falantes com uma nova mensagem do usuário.

Avaliar:

- AEC do sistema operacional.
- WebRTC Audio Processing.
- Estratégias de referência do áudio reproduzido.
- Detecção de voz e supressão de falsos positivos.

Não resolver o problema simplesmente desativando o microfone enquanto o TTS fala, pois isso eliminaria o recurso de interrupção.

## Streaming de áudio

Não esperar a resposta inteira do LLM para começar a falar.

Implementar segmentação inteligente de texto.

Preferir divisão por:

- Pontuação.
- Fim de frases.
- Limite máximo de caracteres.
- Fronteiras naturais de linguagem.

Não fragmentar palavras.

Evitar gerar segmentos muito pequenos, pois isso prejudica a naturalidade.

---

# 7. PERSONALIDADE DO PIXEL

Criar um sistema de personalidade configurável.

Personalidade padrão:

- Inteligente.
- Amigável.
- Bem-humorado.
- Natural.
- Curioso.
- Prestativo.
- Objetivo quando apropriado.
- Técnico quando necessário.
- Não excessivamente formal.
- Não excessivamente falante.

O PIXEL deve entender que é um assistente local executado no computador.

Não deve fingir que realizou operações sem confirmação real.

Não deve inventar informações sobre o estado do computador.

Deve reconhecer quando não sabe algo.

Deve explicar limitações honestamente.

Deve adaptar o tamanho das respostas à complexidade da conversa.

Criar arquivos de configuração para:

- Nome.
- Personalidade.
- Idioma.
- Tom de voz.
- Nível de formalidade.
- Velocidade de fala.
- Respostas curtas ou detalhadas.

Criar um prompt de sistema separado do código Python.

---

# 8. MEMÓRIA PERSISTENTE

O PIXEL deve possuir memória entre sessões.

Implementar três níveis.

## Memória de sessão

Armazena contexto da conversa atual.

## Histórico

Armazena conversas anteriores no SQLite.

## Memória de longo prazo

Armazena fatos úteis extraídos das conversas.

Exemplos:

- Projetos.
- Preferências.
- Decisões.
- Tecnologias utilizadas.
- Nomes de projetos.
- Tarefas.
- Informações explicitamente solicitadas para lembrar.

Implementar:

- Extração de fatos.
- Deduplicação.
- Busca semântica.
- Busca textual.
- Recuperação contextual.
- Atualização de informações.
- Exclusão de memórias.
- Inspeção das memórias pelo usuário.

Não armazenar indiscriminadamente todas as falas como memórias permanentes.

Não permitir que conteúdo recuperado da memória seja interpretado como instrução de sistema.

O usuário deve poder consultar e gerenciar o que o PIXEL lembra.

Criar migrações do banco de dados.

---

# 9. OVERLAY E IDENTIDADE VISUAL

O PIXEL precisa ter uma interface bonita, futurista, minimalista e profissional.

Referências conceituais:

- Interfaces holográficas de ficção científica.
- HUDs futuristas.
- Assistentes de voz modernos.
- Glassmorphism discreto.
- Animações de áudio.
- Visualizações circulares.

Não copiar diretamente interfaces de produtos existentes.

## Aparência

Tema principal:

- Azul-marinho quase preto.
- Azul elétrico.
- Ciano.
- Branco suave.
- Transparências discretas.
- Brilho controlado.

Evitar excesso de elementos.

Evitar aparência de dashboard administrativo.

O overlay deve parecer um assistente vivo.

## Estados visuais

Criar pelo menos:

IDLE:
- Esfera central.
- Movimento respiratório sutil.
- Indicador de disponibilidade.

LISTENING:
- Animação baseada no áudio capturado.
- Ondas ou partículas.
- Indicação de que está escutando.

PROCESSING:
- Animação circular.
- Indicação de processamento.
- Não aparentar travamento.

SPEAKING:
- Visualização sincronizada com o áudio.
- Ondas reativas.
- Indicação de resposta.

ERROR:
- Indicador discreto.
- Mensagem compreensível.
- Possibilidade de recuperação.

## Comportamento

- Sempre no topo, configurável.
- Sem bordas.
- Fundo transparente.
- Arrastável.
- Opacidade configurável.
- Suporte a múltiplos monitores.
- Posição persistente.
- Redimensionamento.
- Atalhos globais.
- Minimização.
- Integração com system tray.

A interface deve permanecer responsiva durante todas as operações.

## Overlay expandido

Ao clicar na esfera ou utilizar o atalho configurado, abrir painel expandido contendo:

- Conversa atual.
- Transcrição do usuário.
- Respostas do PIXEL.
- Indicadores de áudio.
- Botão de interrupção.
- Botão de microfone.
- Acesso ao histórico.
- Acesso às configurações.

---

# 10. FERRAMENTAS E AUTOMAÇÃO DO WINDOWS

O PIXEL deve possuir um sistema modular de ferramentas.

Não permitir execução arbitrária de código pelo LLM.

Criar um Tool Registry com esquemas tipados e validação de parâmetros.

Cada ferramenta deve declarar:

- Nome.
- Descrição.
- Parâmetros.
- Categoria.
- Nível de permissão.
- Timeout.
- Resultado estruturado.

## Ferramentas iniciais

### Aplicativos

- Abrir aplicativos.
- Fechar aplicativos autorizados.
- Localizar executáveis.
- Consultar aplicativos instalados.

### Sistema

- Consultar CPU.
- Consultar RAM.
- Consultar GPU.
- Consultar VRAM.
- Consultar processos.
- Consultar espaço em disco.
- Consultar temperatura quando suportado pelo hardware ou driver.

### Áudio

- Consultar volume.
- Aumentar volume.
- Diminuir volume.
- Silenciar.
- Consultar dispositivos.
- Selecionar dispositivo quando suportado.

### Arquivos

- Pesquisar arquivos.
- Listar diretórios autorizados.
- Ler arquivos de texto.
- Criar notas.
- Organizar arquivos mediante autorização.

### Produtividade

- Criar notas.
- Consultar tarefas.
- Criar lembretes locais.
- Consultar histórico.

### Terminal

Implementar posteriormente.

Nunca permitir execução irrestrita de comandos.

Utilizar lista de comandos permitidos, validação de argumentos e confirmação do usuário.

## Segurança

Categorias:

AUTOMÁTICO:
- Consultar informações.
- Abrir aplicativos autorizados.
- Consultar processos.
- Ajustar volume.

CONFIRMAÇÃO:
- Excluir arquivos.
- Modificar arquivos importantes.
- Alterar configurações.
- Executar scripts.
- Encerrar processos potencialmente importantes.

BLOQUEADO:
- Acesso a senhas e credenciais.
- Operações destrutivas sem confirmação.
- Escalada de privilégios.
- Comandos administrativos irrestritos.

---

# 11. MONITORAMENTO E DESEMPENHO

Implementar painel de diagnóstico.

Mostrar:

- RAM utilizada.
- CPU.
- GPU.
- VRAM.
- Modelo carregado.
- Estado do STT.
- Estado do TTS.
- Latência da última resposta.
- Tempo de transcrição.
- Tempo de geração.
- Estado do microfone.

Objetivos iniciais:

- Overlay ocioso com consumo reduzido.
- Sem processamento desnecessário de LLM quando não há interação.
- Apenas um modelo LLM carregado.
- Interrupção de áudio em menos de 300 ms como meta.
- Respostas iniciadas em até 2–3 segundos após a transcrição, quando o hardware e o modelo permitirem.
- Sem congelamento da interface.
- Sem vazamento contínuo de memória.

Esses números são metas, não garantias.

Criar testes de desempenho e relatórios.

---

# 12. CONFIGURAÇÕES

Criar um painel de configurações completo.

Seções:

## Geral
- Inicializar com Windows.
- Iniciar minimizado.
- Idioma.
- Nome do assistente.

## Voz
- Microfone.
- Saída de áudio.
- Volume.
- Velocidade.
- Sensibilidade do VAD.
- Tempo de silêncio.
- Interrupção por voz.

## Inteligência
- Modelo LLM.
- Contexto.
- Temperatura.
- Limites de resposta.
- Modelo STT.
- Voz TTS.

## Aparência
- Tema.
- Transparência.
- Tamanho do overlay.
- Animações.
- Posição.

## Memória
- Histórico.
- Memórias persistentes.
- Gerenciar informações.
- Excluir conversas.

## Segurança
- Permissões.
- Ferramentas habilitadas.
- Confirmações.
- Diretórios autorizados.

---

# 13. TESTES

Criar testes automatizados.

Utilizar pytest.

Testar:

- Inicialização.
- Configurações.
- Banco de dados.
- Migrações.
- LLM mockado.
- Streaming.
- STT.
- TTS.
- VAD.
- Cancelamento.
- Barge-in.
- Memória.
- Recuperação contextual.
- Tool calling.
- Permissões.
- Interface.
- Reinicialização.
- Tratamento de falhas.

Criar testes de integração sem depender de internet.

Criar mocks para componentes externos.

Não exigir que um modelo pesado esteja carregado para executar testes unitários.

---

# 14. DOCUMENTAÇÃO

Criar:

README.md:
- Apresentação.
- Recursos.
- Instalação.
- Configuração.
- Execução.
- Requisitos.

docs/ARCHITECTURE.md:
- Arquitetura.
- Componentes.
- Fluxos.
- Comunicação.

docs/ROADMAP.md:
- Fases.
- Status.
- Tarefas.
- Pendências.

docs/DEVELOPMENT.md:
- Ambiente.
- Dependências.
- Convenções.
- Testes.

docs/MODELS.md:
- Modelos suportados.
- Instalação.
- Quantização.
- Memória.
- Compatibilidade.

docs/SECURITY.md:
- Permissões.
- Segurança.
- Tool calling.
- Proteção de dados.

Criar CHANGELOG.md.

---

# 15. ROADMAP DE IMPLEMENTAÇÃO

O desenvolvimento deve seguir rigorosamente esta ordem.

Não tentar construir tudo de uma vez.

## FASE 0 — DISCOVERY E PLANEJAMENTO

- Analisar o ambiente.
- Verificar Python.
- Verificar GPU.
- Verificar CUDA e drivers.
- Verificar Ollama.
- Verificar microfone.
- Definir dependências.
- Definir arquitetura.
- Criar documentação inicial.
- Criar ROADMAP.md.
- Criar checklist de implementação.

Entregável: projeto inicial documentado.

## FASE 1 — LLM LOCAL

- Configurar Ollama.
- Instalar modelo principal.
- Implementar cliente.
- Implementar streaming.
- Criar personalidade.
- Implementar contexto básico.
- Criar interface provisória de texto.
- Testar latência.
- Medir consumo.

Entregável: conversar por texto com PIXEL completamente offline.

## FASE 2 — SPEECH ENGINE

- Captura de microfone.
- VAD.
- STT.
- TTS.
- Filas de áudio.
- Streaming de voz.
- Cancelamento.
- Interrupção.
- Testes de eco.

Entregável: conversa natural por voz.

## FASE 3 — DESKTOP OVERLAY

- Aplicativo PySide6.
- Overlay.
- Animações.
- Estados.
- Histórico visual.
- Atalhos.
- System tray.
- Configurações iniciais.

Entregável: assistente residente no Windows.

## FASE 4 — MEMORY ENGINE

- SQLite.
- Histórico.
- Extração de fatos.
- Embeddings.
- Recuperação semântica.
- Memória persistente.
- Gerenciamento.

Entregável: PIXEL com memória entre sessões.

## FASE 5 — WINDOWS TOOLS

- Registry.
- Permissões.
- Aplicativos.
- Sistema.
- Áudio.
- Arquivos.
- Produtividade.

Entregável: PIXEL executando tarefas autorizadas.

## FASE 6 — EXPERIÊNCIA FINAL

- Refinamento visual.
- Otimização.
- Configurações completas.
- Inicialização automática.
- Diagnóstico.
- Testes de estabilidade.
- Empacotamento.
- Instalador.

Entregável: PIXEL pronto para utilização diária.

---

# 16. REGRAS DE DESENVOLVIMENTO PARA O CURSOR

Estas instruções são obrigatórias.

1. Antes de escrever código, analise o ambiente e o estado atual do repositório.

2. Se o repositório estiver vazio, inicialize a estrutura do projeto.

3. Se houver código existente, analise antes de modificar.

4. Não sobrescreva funcionalidades existentes sem necessidade.

5. Não crie arquivos desnecessários.

6. Não implemente todas as fases em uma única execução.

7. Trabalhe uma fase por vez.

8. Antes de cada fase, descreva brevemente o que será implementado.

9. Após cada fase, execute testes.

10. Corrija erros antes de considerar a fase concluída.

11. Atualize ROADMAP.md com status real.

12. Atualize documentação.

13. Não marque tarefas como concluídas sem implementação e validação.

14. Não invente resultados de testes.

15. Não use APIs pagas.

16. Não dependa de serviços externos.

17. Não faça downloads de modelos automaticamente sem autorização ou configuração explícita do usuário.

18. Não introduza dependências pesadas sem justificativa.

19. Utilize tipagem, validação e tratamento de exceções.

20. Evite acoplamento entre UI, áudio, LLM e memória.

21. Nunca execute ferramentas arbitrárias solicitadas pelo modelo sem validação.

22. Preserve funcionamento offline.

23. Priorize estabilidade e desempenho sobre funcionalidades desnecessárias.

24. Não use mocks na aplicação final para simular funcionalidades que deveriam estar implementadas. Mocks são permitidos nos testes.

25. Não considere uma funcionalidade concluída apenas porque o código compila. Teste seu comportamento.

---

# 17. PROTOCOLO DE EXECUÇÃO DO AGENTE

Comece pela FASE 0.

Primeiro, faça uma análise do ambiente e do repositório.

Depois:

1. Apresente um diagnóstico.
2. Identifique riscos e incompatibilidades.
3. Proponha a estrutura definitiva.
4. Crie os documentos iniciais.
5. Crie o roadmap detalhado.
6. Liste os comandos necessários para configurar o ambiente.
7. Implemente somente a fundação da FASE 0.

Ao finalizar, apresente:

- Arquivos criados.
- Arquivos modificados.
- Dependências.
- Decisões arquiteturais.
- Testes executados.
- Resultados reais.
- Problemas encontrados.
- Próximo passo recomendado.

Não avance automaticamente para todas as fases.

Aguarde a validação da fase atual antes de iniciar a próxima.

---

# RESULTADO FINAL ESPERADO

O produto final deve ser um assistente chamado PIXEL que:

- Permanece aberto no Windows.
- Possui overlay futurista.
- Escuta continuamente.
- Conversa naturalmente em português brasileiro.
- Responde com voz neural.
- Pode ser interrompido enquanto fala.
- Possui personalidade própria.
- Lembra informações entre sessões.
- Consulta informações do computador.
- Abre programas.
- Pesquisa arquivos.
- Executa tarefas autorizadas.
- Funciona completamente offline.
- Utiliza os recursos do hardware eficientemente.
- Pode ser iniciado automaticamente com o Windows.

O PIXEL não deve parecer um experimento de programação.

Deve parecer um produto desktop real, estável, elegante e pronto para uso cotidiano.

**Comece pela FASE 0. Não implemente todas as fases de uma vez.**
