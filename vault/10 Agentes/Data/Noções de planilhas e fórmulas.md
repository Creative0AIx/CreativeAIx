---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: formulas sumif countif totais graficos planilha excel
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de planilhas e fórmulas

Agente: [[Data Agent]]

## Organização que não quebra

| Regra | Motivo |
|---|---|
| uma linha é um registro, uma coluna é um campo | filtro, soma e gráfico funcionam |
| cabeçalho numa linha só, sem célula mesclada | os dados continuam uma tabela |
| totais separados dos lançamentos | não entram na própria soma |
| um tipo por coluna | número como texto não soma |
| entradas, cálculos e resumo em abas ou blocos | fica claro o que se edita |

## Fórmulas aceitas pelo app

| Fórmula | Uso | Exemplo |
|---|---|---|
| SUM | somar | =SUM(B2:B30) |
| AVERAGE, MIN, MAX | média, menor, maior | =AVERAGE(B2:B30) |
| COUNT, COUNTA | contar números, contar preenchidos | =COUNTA(A2:A30) |
| COUNTIF | contar com condição | =COUNTIF(C2:C30;"pago") |
| SUMIF | somar por categoria | =SUMIF(A2:A30;"Mercado";B2:B30) |
| IF | escolher | =IF(B2>0;"entrada";"saída") |
| ROUND, ABS | arredondar, valor sem sinal | =ROUND(B2;2) |

## Gráficos

| Quero mostrar | Gráfico |
|---|---|
| comparar categorias | barras, da maior para a menor |
| evolução no tempo | linha com eixo de datas em ordem |
| parte do todo com muitas partes | barras em vez de pizza |

- Título diz o que e a unidade.
- Eixo de barras começa no zero.
