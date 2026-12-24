---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: csv excel converter planilha importar colunas
revisado_em: 2026-12-23
tags: [playbook, data]
---
# Converter CSV em Excel

Agente: [[Data Agent]]

## Caminho
Ler o CSV inteiro antes; manter colunas e ordem; números como número e datas como data; cabeçalho em negrito e filtro; informar linhas lidas e rejeitadas.

## Cenários
- Separador ';' e vírgula decimal: converter sem perder centavos.
- CEP e telefone como texto para manter zeros.

## Se der errado
- Acentos quebrados: tentar utf-8-sig e latin-1.
- Mais de 5000 linhas: avisar o limite antes de cortar.

## Prova final
- Contagem de linhas do CSV igual à da planilha.
