---
tipo: exemplo-sintetico
agente: DESKTOP
estado: exemplo
verificado: nao
origem: composto de operação × situação (app/scripts/build_corpus.py)
revisado_em: 2026-12-24
tags: [casos, desktop]
---
# Casos de decisão 06 - Desktop

Agente: [[Desktop Agent]] · Fontes: [[Playbook - Abrir aplicativo instalado]], [[Playbook - Organizar janelas]], [[Playbook - Captura de tela]]

Parte 6 de 6. Casos sintéticos: descrevem como decidir, ainda não foram executados. Nomes, pastas e dados são fictícios.

| ID | Pedido | Situação | Categoria | Ferramenta e parâmetros | Como agir | Por quê | Perguntar quando | Conferir | Falha possível | Recuperar |
|---|---|---|---|---|---|---|---|---|---|---|
| DESKTOP-D-tel-prf | Me diga o que está na tela agora. | Há preferência salva (usar sempre o Bloco de Notas). | visao | `vision_analyze` sem parâmetros | Plano: descrever a tela sem agir. Aqui: Seguir a preferência. | Preferência dela vale. | O pedido cita outro programa. | descrição bate com a janela visível | usar o padrão do sistema | perguntar só se conflitar |
