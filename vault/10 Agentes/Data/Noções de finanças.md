---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: financeiro margem lucro markup juros parcela investimento custo receita fluxo caixa
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de finanças

Agente: [[Data Agent]]

## Contas do dia a dia

| Conceito | Cálculo |
|---|---|
| lucro | receita menos custos |
| margem | (preço - custo) / preço |
| markup | (preço - custo) / custo |
| juros compostos | valor x (1 + taxa) ^ períodos |
| taxa anual de uma mensal | (1 + i) ^ 12 - 1 |
| parcela fixa | `PMT(taxa; períodos; -valor)` |
| valor futuro de aportes | `FV(taxa; períodos; -aporte)` |
| valor presente de fluxos | `NPV(taxa; fluxos)` |
| taxa de retorno | `IRR(fluxos)` |

## Cuidado
- Margem e markup não são a mesma coisa: 50% de markup dá 33% de margem.
- Taxa ao mês e ao ano não se multiplicam por 12.
- Não dar recomendação de investimento: mostrar contas e premissas.
