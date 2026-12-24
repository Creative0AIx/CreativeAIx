---
tipo: nocao
agente: EXTCODE
estado: curado
verificado: nao
keywords: engenharia agentica claude codex terminal delegar projeto agents permissoes
revisado_em: 2026-12-23
tags: [nocao, extcode]
---
# Engenharia agêntica - Claude Code e Codex

Agente: [[ExtCode Agent]]

## Delegar bem para um agente de código

| Parte | O que escrever |
|---|---|
| objetivo | o comportamento que deve existir no fim |
| onde | pasta do projeto e arquivos prováveis |
| como provar | comando de teste ou de build que precisa passar |
| limites | não fazer commit, push ou publicar sem pedido; não tocar em segredos |
| retorno | o que mudou, o que foi conferido e o que falta |

## Antes e depois

| Momento | Conferir |
|---|---|
| antes | o repositório tem AGENTS.md ou CLAUDE.md com os comandos? há trabalho não salvo? |
| durante | pedidos de permissão dizem o alcance e a finalidade |
| depois | ler o diff e rodar a verificação; não confiar só no resumo |

## Fontes

- Claude Code best practices: https://www.anthropic.com/engineering/claude-code-best-practices
- AGENTS.md: https://agents.md/
- OpenHands: https://docs.all-hands.dev/
