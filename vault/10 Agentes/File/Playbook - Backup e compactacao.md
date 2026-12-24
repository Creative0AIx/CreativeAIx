---
tipo: playbook
agente: FILE
estado: planejado
verificado: nao
keywords: backup zip compactar copia
revisado_em: 2026-10-31
tags: [playbook, file]
---
# Backup e compactacao

Agente: [[File Agent]]

## Limites e aceite
ZIP e descompactacao ainda nao sao ferramentas permitidas do FILE. Oferecer copia delimitada via copy_file quando isso satisfizer o pedido e houver escopo; caso contrario informar a limitacao. Nao emitir shutil.make_archive, extractall ou shell.

## Uso, parada e prova
- Usar: copiar arquivos pedidos para uma pasta de segurança.
- Evitar: criar ou abrir ZIP: não há ferramenta.
- Precisa de: origem e destino.
- Parar e perguntar: o destino já tem arquivo de mesmo nome.
- Se falhar: copiar um a um com copy_file e listar o que faltou.
- Prova final: cada cópia conferida no destino; original intacto.
- Exemplo: “copie os relatórios para a pasta Backup”.
- Contraexemplo: “compacte a pasta” → dizer que não há ZIP e oferecer cópia.
