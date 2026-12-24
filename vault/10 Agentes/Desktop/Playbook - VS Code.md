---
tipo: playbook
agente: DESKTOP
estado: curado
verificado: nao
keywords: vscode code editor arquivo codigo código projeto abrir abra buscar linha paleta
revisado_em: 2026-12-22
tags: [playbook, desktop]
cssclasses: [agent-desktop]
---
# VS Code

Agente: [[Desktop Agent]]

## Caminho
Ctrl+P = abrir arquivo pelo nome; Ctrl+Shift+F = buscar em todos os arquivos; Ctrl+G = ir à linha; Ctrl+Shift+P = paleta de comandos; Ctrl+S = salvar. Pasta inteira: `open_in_editor`. Confira o nome na aba antes de digitar.

## Limites e aceite
O piloto não digita no terminal: pare e peça. Mudar código de um projeto é tarefa do Code Agent ou do Claude/Codex.

## Uso, parada e prova
- Usar: navegar e abrir arquivos no VS Code.
- Evitar: digitar no terminal ou programar: é do Code Agent ou do Claude/Codex.
- Precisa de: o arquivo ou a pasta.
- Parar e perguntar: a aba ativa não é o arquivo pedido.
- Se falhar: abrir a pasta com open_in_editor.
- Prova final: nome do arquivo na aba.
- Exemplo: “abra o main.py no VS Code”.
- Contraexemplo: “rode os testes no terminal” → parar e pedir.
