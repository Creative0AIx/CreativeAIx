---
tipo: playbook
agente: WEB
estado: curado
verificado: nao
keywords: segundo terceiro resultado video link abrir lista
revisado_em: 2026-12-23
tags: [playbook, web]
---
# Abrir resultado especifico

Agente: [[Web Agent]]

## Caminho
Abrir os resultados e usar o piloto para escolher o item pela posição pedida ou pelo título; anúncio não conta; conferir o título aberto.

## Cenários
- 'abra o segundo vídeo' → pular anúncios.
- Lista mudou ao recarregar: não voltar para conferir.

## Se der errado
- Item sumiu: dizer o que há na tela.

## Prova final
- URL e título do item aberto.
