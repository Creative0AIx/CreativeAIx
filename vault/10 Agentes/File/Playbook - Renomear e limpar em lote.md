---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: renomear renomeie lote limpar limpe temporarios temporários antigos apagar apague downloads arquivos
revisado_em: 2026-12-22
tags: [playbook, file]
cssclasses: [agent-file]
---
# Renomear e limpar em lote

Agente: [[File Agent]]

## Caminho
`list_files` na pasta pedida -> montar a lista do que muda (nome atual -> novo) -> mostrar -> `move_file` um a um (renomear é mover para o novo nome) -> relatar o que deu certo e o que falhou.

## Limites e aceite
Apagar só o que a lista mostrou e com confirmação; na dúvida do que é temporário, pergunte. Não entrar em subpastas sem pedido; nome repetido não sobrescreve.

## Uso, parada e prova
- Usar: renomear vários arquivos com uma regra.
- Evitar: apagar o que a lista não mostrou.
- Precisa de: a pasta e a regra do novo nome.
- Parar e perguntar: a regra gera nomes repetidos ou há dúvida sobre o que é temporário.
- Se falhar: renomear os que não colidem e listar os demais.
- Prova final: listagem final com os novos nomes.
- Exemplo: “ponha a data na frente das fotos”.
- Contraexemplo: “limpe o lixo” → perguntar o que conta como lixo.
