# Segurança

O PIXEL executa ações no computador do usuário. O modelo de linguagem não recebe um shell livre.

## Princípios

- Tool Registry com esquema tipado
- Validação de parâmetros antes de qualquer ação
- Timeout por ferramenta
- Resultado estruturado
- Confirmação para ações destrutivas
- Bloqueio de credenciais, elevação de privilégio e comandos administrativos irrestritos
- Rede externa desligada por padrão
- Runtime de IA apenas em localhost

## Categorias

**Automático:** consultas, abrir aplicativo autorizado, ajustar volume, listar e trocar vozes já instaladas.

**Confirmação:** excluir ou modificar arquivos importantes, alterar configurações, executar scripts, encerrar processos sensíveis.

**Bloqueado:** senhas, tokens, operações destrutivas sem confirmação, escalada de privilégio.

## Pesquisa na internet

O PIXEL não acessa a rede. Quando o usuário pede uma pesquisa, `web_search` abre a busca no navegador padrão, e é o navegador que envia o texto ao Google ou ao YouTube. O modelo não pode pesquisar por conta própria: sem um verbo de pesquisa na fala do usuário, a chamada é recusada. Os resultados não são lidos pelo PIXEL.

`open_website` segue a mesma ideia: só abre um endereço que esteja na fala do usuário.

## Dispositivos de áudio

`set_audio_device` muda o fone ou o microfone padrão do Windows, somente quando o usuário pede. A mudança vale para todos os programas e pode ser desfeita do mesmo jeito. Usa a interface `IPolicyConfig`, que a Microsoft não documenta.

## Fechar programas

Uma ordem falada com todas as letras ("fecha o Chrome") fecha direto. Se o verbo foi mal ouvido ou se foi o modelo que decidiu, `close_application` pede confirmação. A ferramenta envia um pedido de fechamento às janelas do programa. Nenhum processo é encerrado à força.

## Memória

Fatos recuperados entram como contexto, nunca como prompt de sistema. O usuário poderá inspecionar e apagar memórias.

## Skills

Uma skill futura só poderá agir por ferramentas registradas. Instalar uma skill não amplia permissões sozinha.
