---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: backup zip compactar copia
revisado_em: 2026-10-31
tags: [playbook, file]
---
# Backup e compactacao

Agente: [[File Agent]]

## Caminho
zip_files ou unzip_file direto no caminho pedido (um passo, sem listar antes) -> dizer onde ficou o arquivo novo.

## Limites e aceite
zip_files cria um .zip novo a partir de um arquivo ou pasta; unzip_file extrai um .zip numa pasta nova. Sem destino dito, fica ao lado da origem, com o mesmo nome. Nada existente e sobrescrito. So ZIP: .rar e .7z nao.

## Uso, parada e prova
- Usar: compactar ou extrair ZIP; copiar arquivos para uma pasta de segurança.
- Evitar: listar antes; criar um arquivo de texto que só descreve a compactação.
- Precisa de: origem e destino.
- Parar e perguntar: o destino já tem arquivo de mesmo nome.
- Se falhar: dizer o motivo; na copia, copiar um a um com copy_file e listar o que faltou.
- Prova final: .zip ou pasta extraida no destino; original intacto.
- Exemplo: “copie os relatórios para a pasta Backup”.
- Exemplo: “compacte a pasta” → zip_files com a pasta em source e o .zip ao lado em destination.
