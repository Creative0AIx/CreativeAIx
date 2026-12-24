---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: downloads antigos limpar espaco velhos mover arquivar
revisado_em: 2026-12-23
tags: [playbook, file]
---
# Limpar Downloads antigos

Agente: [[File Agent]]

## Caminho
Listar por data; propor pasta 'Arquivo/ano-mes'; mover só depois de confirmação do escopo; apagar apenas para a Lixeira e com pedido explícito.

## Cenários
- 'arquivos com mais de 3 meses' → data de modificação.
- Instaladores: agrupar e perguntar.

## Se der errado
- Arquivo em uso: pular e avisar.

## Prova final
- Contagem movida por destino.
