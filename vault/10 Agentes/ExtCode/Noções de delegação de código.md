---
tipo: nocao
agente: EXTCODE
estado: curado
verificado: nao
keywords: delegar codigo cli pasta permissoes
revisado_em: 2026-12-23
tags: [nocao, extcode]
---
# Noções de delegação de código

Agente: [[ExtCode Agent]]

## Antes de delegar

| Conferir | Por quê |
|---|---|
| a pasta do projeto | o agente externo age dentro dela |
| trabalho não salvo no Git | dá para comparar e voltar |
| o objetivo em uma frase e como provar | o resultado fica verificável |
| arquivos que não podem ser tocados | evita surpresa |
| se há segredo na pasta | não deve ir no pedido |

## Depois

| Conferir | Sinal de problema |
|---|---|
| lista de arquivos alterados | arquivo fora da pasta é falha |
| diff | mudança não pedida |
| testes ou build | resumo diz que passou mas não mostra a saída |
| dependências novas | pacote desconhecido |

- Commit, push e publicação só com pedido explícito.
