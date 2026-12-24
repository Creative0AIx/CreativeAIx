---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: nome caminho caractere invalido longo extensao renomear padrao data
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Noções de nomes e caminhos

Agente: [[File Agent]]

## O que o Windows não aceita
- Caracteres `< > : " / \ | ? *`.
- Nomes reservados: CON, PRN, AUX, NUL, COM1 a COM9, LPT1 a LPT9.
- Ponto ou espaço no final do nome.
- Caminhos muito longos (acima de 260 caracteres) falham em vários programas.

## Padrões de nome

| Uso | Padrão |
|---|---|
| ordenar por data | `2026-12-23 reunião com a equipe.md` |
| versões | `contrato v2.docx` |
| fotos | `2026-12-23_viagem_001.jpg` |

## Renomear em lote
- Mostre a lista de antes e depois antes de aplicar.
- Não troque a extensão.
- Destino que já existe ganha um número, nunca sobrescreve.
