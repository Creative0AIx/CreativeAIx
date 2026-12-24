---
tipo: playbook
agente: FILE
estado: planejado
verificado: nao
keywords: duplicados repetidos iguais hash
revisado_em: 2026-10-31
tags: [playbook, file]
---
# Encontrar duplicados

Agente: [[File Agent]]

## Limites e aceite
Funcionalidade pendente de ferramenta deterministica para hash em blocos e manifestos de grupos. find_files busca nomes; nao prova duplicacao. Nao gerar Python para contornar a limitacao nem remover arquivos com base apenas no nome.

## Uso, parada e prova
- Usar: listar nomes parecidos para a pessoa conferir.
- Evitar: afirmar que dois arquivos são iguais ou apagar por nome.
- Precisa de: a pasta.
- Parar e perguntar: a pessoa quer apagar os repetidos.
- Se falhar: entregar a lista como candidatos, sem apagar.
- Prova final: lista de caminhos vinda de find_files.
- Exemplo: “tem arquivo repetido aqui?” → candidatos por nome.
- Contraexemplo: “apague as duplicatas” → não há prova de conteúdo; não apagar.
