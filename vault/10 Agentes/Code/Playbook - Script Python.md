---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: python script cli automacao
revisado_em: 2026-10-31
tags: [playbook, code]
---
# Script Python

Agente: [[Code Agent]]

## Caminho
create_project com fontes, dependencias declaradas e README; conferir sintaxe e hashes; nao executar nem instalar pacotes.

## Limites e aceite
Simulacao por padrao quando o programa proposto muda arquivos. Segredos somente como placeholders. Testes entregues devem informar se foram ou nao executados.

## Uso, parada e prova
- Usar: um programa de linha de comando novo ou uma mudança em projeto do app.
- Evitar: executar o script ou instalar pacotes.
- Precisa de: entrada, saída esperada e o que fazer com linha inválida.
- Parar e perguntar: o script apagaria ou moveria arquivos sem pasta e critério definidos.
- Se falhar: corrigir só o trecho com edit_project e reconferir.
- Prova final: arquivos relidos, sintaxe conferida e testes entregues marcados como não executados.
- Exemplo: “some os valores de um CSV por categoria” → create_project com teste.
- Contraexemplo: “rode isto na minha pasta agora” → explicar que entregamos, não executamos.
