---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: powershell csv json agrupar somar filtrar duplicados codificacao
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Comandos PowerShell - Dados

Agente: [[Data Agent]]

Para orientar a pessoa: o agente cria planilhas pelas ferramentas dele; comandos de terminal quem roda é ela.

## Ler e conferir

- Ver o cabeçalho e as primeiras linhas de um CSV: a pessoa roda `Get-Content .\dados.csv -TotalCount 5`
- Abrir CSV brasileiro com ponto e vírgula e acentos: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' -Encoding UTF8`
- Contar quantas linhas de dados o CSV tem: a pessoa roda `(Import-Csv .\dados.csv -Delimiter ';').Count`
- Listar os valores únicos de uma coluna: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' | Select-Object -ExpandProperty categoria -Unique`

## Resumir

- Agrupar e contar por categoria: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' | Group-Object categoria | Select-Object Name, Count`
- Somar coluna de valores com vírgula decimal: a pessoa roda `$br=[cultureinfo]'pt-BR'; (Import-Csv .\dados.csv -Delimiter ';' | ForEach-Object {[decimal]::Parse($_.valor,$br)} | Measure-Object -Sum).Sum`
- Filtrar só as linhas pagas: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' | Where-Object status -eq 'pago'`
- Achar e-mails duplicados em um cadastro: a pessoa roda `Import-Csv .\clientes.csv -Delimiter ';' | Group-Object email | Where-Object Count -gt 1`
- Ordenar por uma coluna: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' | Sort-Object nome`

## Converter e salvar

- Salvar CSV para o Excel brasileiro abrir certo: a pessoa roda `$linhas | Export-Csv .\saida.csv -Delimiter ';' -Encoding UTF8 -NoTypeInformation`
- Ler um arquivo JSON: a pessoa roda `Get-Content .\dados.json -Raw -Encoding UTF8 | ConvertFrom-Json`
- Transformar CSV em JSON: a pessoa roda `Import-Csv .\dados.csv -Delimiter ';' | ConvertTo-Json -Depth 5 | Out-File dados.json -Encoding utf8`
