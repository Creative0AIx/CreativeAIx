---
tipo: nocao
agente: DESKTOP
estado: curado
verificado: nao
keywords: automacao interface janela botao campo foco clicar digitar elemento uia visao esperar
revisado_em: 2026-12-23
tags: [nocao, desktop]
---
# Noções de automação de interface

Agente: [[Desktop Agent]]

## Ordem de confiança para agir

| Meio | Quando |
|---|---|
| rotina pronta do app e `ms-settings:` | o que ela cobre |
| atalho de teclado | ação padrão da janela em foco |
| árvore de acessibilidade (`uia_click`, `uia_type`) | controle com nome visível |
| visão (`vision_click`) | app desenhado sem nomes (jogos, canvas) |

## Antes de digitar
- A janela certa está na frente e o campo está focado.
- Campo com texto: saber se é para substituir ou acrescentar.
- Texto longo entra por colagem; conferir o final.

## Esperar direito
- Esperar pela janela ou pelo elemento, com tempo limite, não por segundos fixos.
- Tela de carregamento: esperar sumir o indicador.

## Sinais de problema

| Sinal | Ação |
|---|---|
| botão acinzentado | falta preencher algo ou não há permissão |
| diálogo de erro | ler o texto e relatar, sem clicar às cegas |
| pedido de administrador | decisão da pessoa |
| clique sem mudança na tela | conferir foco, escala e se o elemento é outro |

- Atalhos que abrem execução (Win, Win+R, Win+X, Win+S, Ctrl+Esc, Ctrl+Shift+Esc) são bloqueados pelo app: use a busca de apps.
