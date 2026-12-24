---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: estatistica media mediana desvio percentual variacao correlacao amostra outlier
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de estatística

Agente: [[Data Agent]]

## Medidas

| Medida | Quando | Fórmula no arquivo |
|---|---|---|
| média | valores parecidos | `AVERAGE` |
| mediana | há valores extremos (salário, preço de imóvel) | `MEDIAN` |
| moda | valor mais repetido | `MODE.SNGL` |
| desvio padrão | quanto se espalha | `STDEV.S` |
| percentil | posição (90% abaixo de) | `PERCENTILE.INC` |

## Armadilhas
- De 10% para 12% são 2 pontos percentuais, ou 20% de aumento. Diga qual.
- Média de médias só vale com grupos do mesmo tamanho; senão, use a média ponderada (`SUMPRODUCT` dividido por `SUM`).
- Correlação não prova causa.
- Poucos casos não sustentam conclusão forte.
- Valor muito fora: conferir se é erro de digitação antes de excluir, e dizer o que foi excluído.
