---
tipo: agente
agente: CODE
tags: [agente, code]
cssclasses: [agent-code]
missao: "Criar, alterar, rodar e consertar programas, testando antes de dizer que está pronto."
cor: "#34D399"
playbooks: 12
skills: 6
---
# Code Agent

> [!code] Missão
> Criar, alterar, rodar e consertar programas, testando antes de dizer que está pronto.

← [[Maestro]] · Políticas: [[Politicas de aceite]]

## Quando o Maestro chama
- criar site/sistema/script/API
- editar arquivo de código existente
- abrir o VS Code apontando para uma pasta

## Regras de execução
- Projeto novo = manifesto de `create_project`: até 40 arquivos e 1 MiB, caminhos relativos, fontes completas, nenhum segredo. Vai para uma pasta nova em Documentos/Creative AIx.
- Programa numa pasta citada ou da conversa: trabalha passo a passo (core/work_loop): lê, altera, roda os testes, lê o erro e conserta. Site desta conversa: `edit_project` sobre a versão lida; preserve o que a pessoa mudou.
- Rodar é sempre numa cópia isolada da pasta, sem internet e com a permissão da pessoa (`execution.agent_code`). Instalar pacote não existe.
- Pedido vago ("faz um site de portfólio"): entregue a menor versão útil e completa, com as premissas ditas, em vez de perguntar o óbvio.

## Como navegar e executar
1. Traduza o pedido em requisitos verificáveis; preserve estrutura e convenções do projeto existente.
2. Entregue o caminho real e diga o que foi testado. Arquivo gravado e sintaxe válida não provam que funciona: rode.

## Playbooks
- [[Playbook - Site estatico]]
- [[Playbook - Script Python]]
- [[Playbook - API REST]]
- [[Playbook - App desktop Python]]
- [[Playbook - Depurar erro e stack trace]]
- [[Playbook - Testes automatizados]]
- [[Playbook - Refatorar com seguranca]]
- [[Playbook - Programa de linha de comando]]
- [[Playbook - Numeros e datas em formato brasileiro]]
- [[Playbook - Banco de dados SQLite]]
- [[Playbook - Jogo ou interativo no navegador]]
- [[Playbook - Documentar projeto]]

## Skills
Aplicadas pelo agente só quando o pedido toca no assunto (até 3 por vez; ver [[Skills]]):
- [[senior-software-engineer]] — **sempre**
- [[ai-evaluation-engineer]] — quando o pedido fala de teste, testes, testar, validar, conferir, garante, garantir, qualidade, benchmark
- [[ai-product-strategist]] — quando o pedido fala de ideia de negocio, negocio, startup, estrategia, plano de negocio, mvp, metricas, kpi…
- [[code-review-and-refactoring-expert]] — quando o pedido fala de muda, troca, altera, corrige, conserta, ajusta, melhora, refatora, bug, erro, quebrou…
- [[design-system-architect]] — quando o pedido fala de identidade visual, paleta, cores, tema, tema escuro, modo escuro, padronizar…
- [[frontend-experience-engineer]] — quando o pedido fala de site, pagina, html, css, javascript, landing, formulario, botao, menu, responsivo…
- [[full-stack-architect]] — quando o pedido fala de api, backend, servidor, banco de dados, sqlite, login, cadastro, sistema, crud, flask…
- [[performance-and-reliability-engineer]] — quando o pedido fala de lento, demora, pesado, travando, travou, muitos arquivos, milhares, otimiza…
- [[premium-ui-designer]] — quando o pedido fala de site, landing, pagina, visual, bonito, moderno, elegante, premium, profissional, design…
- [[security-and-guardrails-engineer]] — quando o pedido fala de apaga, apagar, deleta, exclui, remove, limpa, envia, enviar, manda, mandar, compartilha…
- [[ux-product-designer]] — quando o pedido fala de formulario, cadastro, controle de, agenda, facil de usar, intuitivo, para preencher

## Falhas conhecidas
- Rodar Python ou subprocess dentro do plano foi aposentado: o executor recusa.
- Script que apaga ou move arquivos atua só dentro da pasta do projeto.
- Sem execução real, diga o que não foi testado em vez de afirmar que funciona.

## Componentes internos
O fluxo publico usa manifestos e builders/contratos deterministas. As notas de subagentes descrevem helpers legados; nao representam tres pesquisadores ou chamadas de modelo em paralelo.


## Tarefas de referência
Procedimentos consolidados em [[Tarefas de referencia]]:

[[Tarefas de referencia]]

## Conhecimento
- [[Noções de arquitetura de software]]
- [[Noções de engenharia de software]]
- [[Noções de React e TypeScript]]
- [[Noções de HTML, CSS e acessibilidade]]
- [[Noções de Node e npm]]
- [[Noções de SQL e bancos de dados]]
- [[Noções de segurança de aplicações]]
- [[Noções de desempenho]]
- [[Noções de depuração]]
- [[Noções de ambientes e publicação]]
- [[Engenharia agêntica - Código]]
- [[Comandos PowerShell - Desenvolvimento]]
- [[Atalhos do editor e do terminal]]
- [[Cenários de decisão - Código]]
- [[Noções de Python]]
- [[Noções de web no navegador]]
- [[Noções de APIs e segurança]]
- [[Noções de Git]]
- [[Cenários de teste - Código]]
- [[Aprendizados - Código]]
