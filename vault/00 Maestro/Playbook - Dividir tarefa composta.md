---
tipo: playbook
agente: MAESTRO
estado: curado
verificado: nao
keywords: pesquisar planilha relatorio projeto etapas varias tarefa composta
revisado_em: 2026-12-23
tags: [playbook, maestro]
---
# Dividir tarefa composta

Agente: [[Maestro]]

## Caminho
Uma subtarefa por agente, na ordem das dependências: ler/pesquisar, depois criar, depois conferir. Passar resultado por output_summary; parar se a etapa que alimenta as outras falhar.

## Cenários
- Pesquisa → planilha → relatório.
- CSV → programa → README.
- Mudança de requisito no meio: refazer só o que depende dela.

## Se der errado
- Ferramenta falhou: trocar o caminho uma vez; não repetir o mesmo plano.

## Prova final
- Cada entrega com caminho real e o que ficou pendente dito.
