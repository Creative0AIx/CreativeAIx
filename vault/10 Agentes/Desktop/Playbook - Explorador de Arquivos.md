---
tipo: playbook
agente: DESKTOP
estado: curado
verificado: nao
keywords: explorador arquivo arquivos pasta renomear renomeie pesquisar procure mover copiar lixeira
revisado_em: 2026-12-22
tags: [playbook, desktop]
cssclasses: [agent-desktop]
---
# Explorador de Arquivos

Agente: [[Desktop Agent]]

## Caminho
Win+E ou `open_path` na pasta. Ctrl+L = barra de endereço (digite o caminho e Enter); F3 = pesquisar na pasta; Alt+↑ = pasta acima; F2 = renomear; Ctrl+Shift+N = nova pasta; Ctrl+C / Ctrl+X / Ctrl+V = copiar, recortar, colar. Confira o nome na lista depois de cada mudança.

## Limites e aceite
Delete manda para a Lixeira e só com pedido explícito. Nunca Shift+Delete. Nome já existente: não sobrescrever; avisar.

## Uso, parada e prova
- Usar: a pessoa quer ver a operação na janela do Explorador.
- Evitar: mover ou renomear em lote: é do FILE.
- Precisa de: a pasta e o item.
- Parar e perguntar: há nomes repetidos ou o alvo não aparece.
- Se falhar: usar o FILE, que confere cada caminho.
- Prova final: nome presente na pasta de destino.
- Exemplo: “abra a pasta Documentos”.
- Contraexemplo: “apague tudo daí” → listar antes e confirmar.
