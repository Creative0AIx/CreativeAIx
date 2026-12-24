---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: tabela dinamica resumo agrupar somar por categoria mes totais consolidar
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de tabelas dinâmicas e resumos

Agente: [[Data Agent]]

## Resumo por fórmula (vai pronto no arquivo)

| Resumo | Fórmula |
|---|---|
| soma por categoria | `SUMIFS(valores; categorias; A2)` |
| contagem por status | `COUNTIFS(status; "pago")` |
| média por grupo | `AVERAGEIFS(valores; grupos; A2)` |
| por mês | `SUMIFS(valores; datas; ">="&início; datas; "<="&EOMONTH(início; 0))` |
| lista sem repetidos | `UNIQUE(intervalo)` (Excel 365) |

## Tabela dinâmica no Excel
1. Dados como Tabela (Ctrl+T).
2. Inserir, Tabela dinâmica.
3. Categoria em Linhas, valor em Valores, data em Colunas.
4. Atualizar depois de mudar os dados.

- O arquivo entregue pode trazer o resumo por fórmulas; a tabela dinâmica a pessoa insere.
