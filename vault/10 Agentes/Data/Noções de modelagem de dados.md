---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: modelagem tabela coluna cadastro registro id lista organizar planilha abas
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de modelagem de dados

Agente: [[Data Agent]]

## Tabela bem feita
- Uma linha por registro, uma coluna por informação.
- Cabeçalho único na primeira linha, sem célula mesclada.
- Um tipo por coluna (data é data, número é número).
- Total em linha separada ou em aba de resumo, nunca no meio dos dados.

## Separar em abas

| Aba | Guarda |
|---|---|
| dados | lançamentos brutos |
| cadastros | listas de categorias, clientes, produtos |
| resumo | fórmulas e gráficos sobre os dados |

## Chaves e listas
- Identificador único quando nomes podem repetir.
- Validação por lista para categorias evita "Mercado" e "mercado ".
- Buscar em outra aba com `XLOOKUP` (ou `INDEX`+`MATCH` em versões antigas).
