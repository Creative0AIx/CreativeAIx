---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: codificacao acento utf bom csv quebra linha caracteres estranhos
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Noções de texto e codificação

Agente: [[File Agent]]

## Acentos quebrados

| Aparece | Causa | Resolver |
|---|---|---|
| `Ã©` no lugar de `é` | UTF-8 lido como ANSI | abrir como UTF-8 |
| `�` | ANSI lido como UTF-8 | abrir como Windows-1252 e salvar em UTF-8 |
| CSV com acento errado no Excel | falta BOM | salvar como UTF-8 com BOM ou importar por Dados |

## CSV no Brasil
- Separador `;` e vírgula decimal no Excel em português.
- Texto com `;` ou quebra de linha fica entre aspas.

## Quebra de linha
- Windows usa CRLF; Linux e macOS usam LF. Editores modernos entendem os dois.
