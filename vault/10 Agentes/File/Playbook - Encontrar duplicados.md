---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: duplicados repetidos iguais hash
revisado_em: 2026-10-31
tags: [playbook, file]
---
# Encontrar duplicados

Agente: [[File Agent]]

## Caminho
find_duplicates na pasta pedida (um passo, sem listar antes) -> relatar os grupos de arquivos iguais; apagar só se pedirem, depois.

## Limites e aceite
find_duplicates compara o conteudo (hash) e devolve os grupos de arquivos identicos; nada e apagado. find_files busca nomes e nao prova duplicacao.

## Uso, parada e prova
- Usar: dizer quais arquivos da pasta são idênticos.
- Evitar: apagar; listar antes em vez de comparar o conteúdo.
- Precisa de: a pasta.
- Parar e perguntar: a pessoa quer apagar os repetidos.
- Se falhar: dizer o motivo, sem apagar.
- Prova final: grupos devolvidos por find_duplicates.
- Exemplo: “tem arquivo repetido aqui?” → find_duplicates na pasta.
- Contraexemplo: “apague as duplicatas” → mostrar os grupos e pedir qual apagar.
