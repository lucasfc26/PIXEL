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

## Memória

Fatos recuperados entram como contexto, nunca como prompt de sistema. O usuário poderá inspecionar e apagar memórias.

## Skills

Uma skill futura só poderá agir por ferramentas registradas. Instalar uma skill não amplia permissões sozinha.
