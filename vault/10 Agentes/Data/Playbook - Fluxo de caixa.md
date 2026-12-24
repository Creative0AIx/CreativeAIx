---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: fluxo caixa financeiro entradas saidas saldo orcamento
revisado_em: 2026-10-31
tags: [playbook, data]
---
# Fluxo de caixa

Agente: [[Data Agent]]

## Caminho
create_workbook com Data, Descricao, Entrada, Saida e Saldo; manter formulas e referencias na propria aba.
Conferir saldo inicial informado, períodos e sinais. Exemplo de conferência com dados fictícios: 100 + 30 - 10 = 120. Se faltar saldo inicial, identificar a variação líquida sem inventar o saldo.

## Limites e aceite
Saldo = anterior + entrada - saida. Separar dados reais de exemplos. Resumo em outra aba precisa de dados explicitos, sem vinculo/formula entre abas. Nao inventar juros, impostos ou saldos.

## Uso, parada e prova
- Usar: planilha de entradas, saídas e saldo.
- Evitar: projeções com juros ou impostos não informados.
- Precisa de: lançamentos ou pedido de modelo vazio; saldo inicial se houver.
- Parar e perguntar: datas ou sinais ambíguos.
- Se falhar: create_workbook de novo com as linhas corrigidas; não sobrescrever a anterior sem pedido.
- Prova final: XLSX reaberto: fórmulas presentes e um saldo conferido à mão.
- Exemplo: “fluxo de caixa de novembro” → colunas e fórmulas.
- Contraexemplo: “quanto vou lucrar ano que vem?” → pedir premissas, não inventar.
