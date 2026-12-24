---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: react typescript componente estado hook efeito tipos lista chave formulario
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de React e TypeScript

Agente: [[Code Agent]]

## Estado e efeitos

| Situação | Faça |
|---|---|
| valor calculado de outro estado | calcule na renderização, sem efeito |
| sincronizar com algo externo (timer, socket, DOM) | `useEffect` com função de limpeza |
| estado compartilhado entre irmãos | suba para o pai ou use um armazenamento |
| lista renderizada | `key` estável do dado, nunca o índice se a ordem muda |
| campo de formulário | controlado, com valor e `onChange` |

## Desempenho
- Meça antes de `useMemo`, `useCallback` ou `memo`.
- Lista grande: virtualize ou pagine.
- Animação contínua fora do ciclo do React (ref e `requestAnimationFrame`).

## TypeScript
- Ligue `strict`.
- `unknown` em vez de `any` para dado externo, com validação antes de usar.
- União discriminada (`{ kind: "ok" } | { kind: "erro"; motivo: string }`) para estados.
- Tipos da API num arquivo só, reaproveitados no cliente.
