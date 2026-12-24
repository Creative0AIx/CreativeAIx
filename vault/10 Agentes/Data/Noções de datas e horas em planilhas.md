---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: data hora prazo dias uteis vencimento idade mes ano ponto horas trabalhadas
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de datas e horas em planilhas

Agente: [[Data Agent]]

## Como o Excel guarda
- Data é um número de série; hora é fração do dia (12:00 = 0,5).
- Horas acima de 24 com o formato `[h]:mm`.
- Turno que passa da meia-noite: `MOD(fim - início; 1)`.

## Fórmulas

| Necessidade | Fórmula |
|---|---|
| hoje | `TODAY()` |
| dias entre datas | `fim - início` |
| dias úteis com feriados | `NETWORKDAYS(início; fim; feriados)` |
| último dia do mês | `EOMONTH(data; 0)` |
| somar meses | `EDATE(data; n)` |
| idade em anos | `DATEDIF(nascimento; TODAY(); "y")` |
| vencido? | `IF(vencimento < TODAY(); "vencido"; "em dia")` |

- No arquivo as fórmulas são gravadas em inglês; o Excel em português mostra traduzidas.
