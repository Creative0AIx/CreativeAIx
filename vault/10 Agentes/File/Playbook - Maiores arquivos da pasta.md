---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: maiores arquivos ocupando espaco tamanho disco cheio
revisado_em: 2026-12-23
tags: [playbook, file]
---
# Maiores arquivos da pasta

Agente: [[File Agent]]

## Caminho
Listar a pasta e subpastas do escopo, ordenar por tamanho, mostrar os 10 maiores com caminho; não apagar sem pedido.

## Cenários
- Vídeos grandes: sugerir mover, não apagar.

## Se der errado
- Pasta do sistema: fora do escopo.

## Prova final
- Lista ordenada com tamanhos.
