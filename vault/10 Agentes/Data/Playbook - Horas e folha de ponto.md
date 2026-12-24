---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: horas ponto jornada entrada saida banco horas
revisado_em: 2026-12-23
tags: [playbook, data]
---
# Horas e folha de ponto

Agente: [[Data Agent]]

## Caminho
Colunas data, entrada, saída, intervalo e horas em decimal (ROUND); total por semana; extra com IF sobre a jornada.

## Cenários
- Virada de meia-noite: somar 24h quando saída < entrada.
- Intervalo em minutos convertido para horas.

## Se der errado
- Sem jornada informada: perguntar ou deixar célula editável.

## Prova final
- Exemplo de um dia confere à mão.
