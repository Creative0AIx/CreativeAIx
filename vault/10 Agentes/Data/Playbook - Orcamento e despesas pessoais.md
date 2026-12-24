---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: orcamento despesas gastos mensal categorias receitas saldo
revisado_em: 2026-12-23
tags: [playbook, data]
---
# Orcamento e despesas pessoais

Agente: [[Data Agent]]

## Caminho
Abas Lançamentos (data, descrição, categoria, valor) e Resumo com SUMIF por categoria, total e saldo; gráfico de barras do resumo; linhas vazias para continuar preenchendo.

## Cenários
- Sem valores informados: 3 linhas marcadas como exemplo.
- Meta por categoria: coluna meta e diferença.
- Vários meses: coluna mês e resumo por mês.

## Se der errado
- Categoria digitada diferente quebra o SUMIF: listar as categorias válidas no Resumo.

## Prova final
- Fórmulas presentes, totais batem com os exemplos e o caminho do arquivo informado.
