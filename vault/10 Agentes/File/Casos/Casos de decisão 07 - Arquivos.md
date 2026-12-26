---
tipo: exemplo-sintetico
agente: FILE
estado: exemplo
verificado: nao
origem: composto de operação × situação (app/scripts/build_corpus.py)
revisado_em: 2026-12-24
tags: [casos, file]
---
# Casos de decisão 07 - Arquivos

Agente: [[File Agent]] · Fontes: [[Playbook - Organizar pasta por tipo]], [[Playbook - Encontrar arquivo pelo nome ou tipo]], [[Playbook - Ler e resumir arquivo]]

Parte 7 de 7. Casos sintéticos: descrevem como decidir, ainda não foram executados. Nomes, pastas e dados são fictícios.

| ID | Pedido | Situação | Categoria | Ferramenta e parâmetros | Como agir | Por quê | Perguntar quando | Conferir | Falha possível | Recuperar |
|---|---|---|---|---|---|---|---|---|---|---|
| FILE-D-edi-apr | Abra o script C:\Exemplo\rotina.py no editor. | O plano foi mostrado e ela não aprovou. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Não executar nada e perguntar o que mudar. | Sem aprovação não há efeito. | Ela não disse o motivo. | nenhum processo do script foi iniciado | executar a parte "segura" sem avisar | ajustar o plano e mostrar de novo |
