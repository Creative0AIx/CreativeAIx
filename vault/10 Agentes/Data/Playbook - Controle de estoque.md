---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: estoque produtos entradas saidas minimo inventario
revisado_em: 2026-12-23
tags: [playbook, data]
---
# Controle de estoque

Agente: [[Data Agent]]

## Caminho
Abas Produtos (código, nome, mínimo) e Movimentos (data, código, entrada, saída); saldo por SUMIF e alerta IF quando abaixo do mínimo.

## Cenários
- Saída maior que o saldo: marcar em vez de recusar.
- Produto sem código: gerar sequência P001.

## Se der errado
- Editar saldo na mão: avisar que o saldo é calculado.

## Prova final
- Um movimento de exemplo altera o saldo.
