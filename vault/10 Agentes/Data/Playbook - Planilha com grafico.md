---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: planilha excel grafico gastos vendas
revisado_em: 2026-10-31
tags: [playbook, data]
---
# Planilha com grafico

Agente: [[Data Agent]]

## Caminho
create_workbook: rows com cabecalho, dados e formulas locais; charts bar/line com column numerica; builder reabre o XLSX e confere as estruturas.
Conferir intervalo, rótulos e coluna numérica no arquivo reaberto. Diferenciar presença de fórmula de resultado recalculado.

## Limites e aceite
Primeira coluna: categorias. Formulas permitidas: SUM, AVERAGE, MIN, MAX, COUNT, COUNTA, COUNTIF, SUMIF, IF, ROUND, ABS. Sem macros, vinculos externos, PieChart ou formulas entre abas. Nao afirmar recalculo.

## Uso, parada e prova
- Usar: planilha com gráfico de barras ou linhas.
- Evitar: pizza, macros ou vínculos externos.
- Precisa de: categorias e uma coluna numérica.
- Parar e perguntar: não há coluna numérica ou o intervalo é ambíguo.
- Se falhar: entregar só a tabela e dizer por que o gráfico não saiu.
- Prova final: XLSX reaberto com o gráfico apontando para o intervalo certo.
- Exemplo: “gráfico das vendas por mês”.
- Contraexemplo: “gráfico de pizza” → oferecer barras e avisar.
