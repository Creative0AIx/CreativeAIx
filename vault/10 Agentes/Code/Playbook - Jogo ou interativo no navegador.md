---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: jogo calculadora quiz interativo javascript canvas botoes
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Jogo ou interativo no navegador

Agente: [[Code Agent]]

## Caminho
create_project com index.html, estilo.css e app.js sem dependências; estado num objeto; eventos com addEventListener; teclado e toque; reiniciar sempre disponível.

## Cenários
- Quiz: perguntas em array, pontuação, tela final com acertos.
- Calculadora: não usar eval; tratar divisão por zero.
- Jogo da memória: bloquear cliques enquanto as cartas viram.

## Se der errado
- Tela pequena cortando botões: grid flexível.
- Animação travando: requestAnimationFrame.

## Prova final
- Arquivos gravados e abertos só se a pessoa pedir; regras do jogo no README.
