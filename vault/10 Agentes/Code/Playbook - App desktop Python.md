---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: app desktop gui tkinter interface
revisado_em: 2026-10-31
tags: [playbook, code]
---
# App desktop Python

Agente: [[Code Agent]]

## Caminho
create_project com fontes e instrucoes de execucao separadas. Nao iniciar GUI gerada nem executa-la dentro do assistente.

## Limites e aceite
Separar estado e interface, documentar dependencias e estados de erro. Validacao de sintaxe nao valida comportamento da GUI.

## Uso, parada e prova
- Usar: criar o código de um app de janela.
- Evitar: abrir ou operar um programa já instalado (Desktop).
- Precisa de: o que a tela faz e quais dados guarda.
- Parar e perguntar: o pedido depende de biblioteca ou serviço não informado.
- Se falhar: edit_project sobre o projeto gravado; revert_project volta a versão anterior.
- Prova final: fontes relidas e sintaxe conferida; interface declarada como não validada.
- Exemplo: “faça um app de lista de tarefas” → create_project.
- Contraexemplo: “abra minha calculadora” → DESKTOP, não CODE.
