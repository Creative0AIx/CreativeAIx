---
tipo: nocao
agente: MAESTRO
estado: curado
verificado: nao
keywords: engenharia agentica coordenacao padrao roteamento paralelo orquestrador avaliador delegar
revisado_em: 2026-12-23
tags: [nocao, maestro]
---
# Engenharia agêntica - Coordenação

Agente: [[Maestro]]

## Escolher o padrão mais simples que resolve

| Padrão | Quando usar | Quando não usar |
|---|---|---|
| resposta direta | pergunta, explicação, ideia | precisa agir no computador |
| roteamento | tipos de pedido bem diferentes, um especialista por tipo | o pedido cabe em quem já está |
| encadeamento | passos fixos em que um alimenta o outro | passos independentes |
| paralelo | partes independentes, sem arquivo em comum | uma depende do resultado da outra |
| orquestrador e trabalhadores | subtarefas só aparecem durante o trabalho | o plano já é conhecido |
| avaliador e otimizador | existe critério claro e revisar melhora | não dá para julgar a melhora |

## Passar uma tarefa para um agente

| Parte do pedido ao agente | Conteúdo |
|---|---|
| objetivo | o resultado que precisa existir no fim |
| contexto | arquivos, janela, dados e o que já foi decidido |
| limites | o que não tocar e o que exige confirmação |
| saída | formato esperado |
| prova | como conferir que terminou |

## Lições de sistemas com vários agentes

- Mais agentes custam mais chamadas: só quando o ganho paga.
- Erro volta resumido para o plano, com o que já foi tentado.
- Humano no circuito nas ações que não têm volta.
- Guardar o estado fora da conversa para retomar sem repetir efeito.

## Fontes

- Building effective agents: https://www.anthropic.com/engineering/building-effective-agents
- Sistema de pesquisa com vários agentes: https://www.anthropic.com/engineering/built-multi-agent-research-system
- 12-Factor Agents: https://github.com/humanlayer/12-factor-agents
