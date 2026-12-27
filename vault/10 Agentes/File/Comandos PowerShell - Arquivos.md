---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: powershell arquivo pasta listar maiores procurar copiar mover renomear apagar espaco
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Comandos PowerShell - Arquivos

Agente: [[File Agent]]

Para orientar a pessoa: o agente usa as ferramentas dele; comandos de terminal quem roda é ela.

## Encontrar e medir

- Listar os maiores arquivos de uma pasta: a pessoa roda `Get-ChildItem -Recurse -File | Sort-Object Length -Descending | Select-Object -First 20 FullName, @{n='MB';e={[math]::Round($_.Length/1MB,1)}}`
- Ver arquivos modificados nos últimos 7 dias: a pessoa roda `Get-ChildItem -Recurse -File | Where-Object LastWriteTime -gt (Get-Date).AddDays(-7)`
- Contar arquivos por extensão: a pessoa roda `Get-ChildItem -Recurse -File | Group-Object Extension | Sort-Object Count -Descending`
- Procurar arquivo por parte do nome: a pessoa roda `Get-ChildItem -Recurse -Filter "*contrato*"`
- Procurar um texto dentro dos arquivos: a pessoa roda `Get-ChildItem -Recurse -Include *.txt,*.md,*.csv | Select-String "texto"`
- Somar o tamanho de uma pasta em GB: a pessoa roda `[math]::Round((Get-ChildItem -Recurse -File | Measure-Object Length -Sum).Sum/1GB,2)`
- Achar pastas vazias: a pessoa roda `Get-ChildItem -Recurse -Directory | Where-Object { -not (Get-ChildItem $_.FullName -Force) }`
- Comparar o conteúdo de duas pastas por nome e tamanho: a pessoa roda `Compare-Object (Get-ChildItem .\A) (Get-ChildItem .\B) -Property Name, Length`
- Confirmar duplicados pelo conteúdo, não pelo nome: a pessoa roda `Get-ChildItem -Recurse -File | Get-FileHash | Group-Object Hash | Where-Object Count -gt 1`

## Organizar

- Criar pasta: a pessoa roda `New-Item -ItemType Directory -Force "Backup"`
- Copiar uma pasta inteira: a pessoa roda `Copy-Item .\origem .\destino -Recurse`
- Mover arquivos PDF para uma pasta: a pessoa roda `Move-Item *.pdf .\PDFs -WhatIf` e tira o `-WhatIf` depois de conferir
- Renomear fotos pela data com prévia: a pessoa roda `Get-ChildItem *.jpg | Rename-Item -NewName { "{0:yyyy-MM-dd}_{1}" -f $_.LastWriteTime, $_.Name } -WhatIf`
- Abrir a pasta atual no Explorador: a pessoa roda `explorer.exe .`

## Compactar (o agente faz com zip_files e unzip_file; abaixo, o mesmo à mão)

- Compactar uma pasta em zip: a pessoa roda `Compress-Archive -Path .\pasta\* -DestinationPath pasta.zip`
- Extrair um zip: a pessoa roda `Expand-Archive pasta.zip -DestinationPath .\extraido`

## Apagar

- Remove-Item apaga de vez, sem passar pela Lixeira: para apagar com volta, usar o Explorador e a tecla Delete.
- Antes de qualquer remoção em lote, rodar com `-WhatIf` e conferir a lista.
