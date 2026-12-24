---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: sql banco dados tabela consulta indice sqlite postgres transacao chave
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de SQL e bancos de dados

Agente: [[Code Agent]]

## Modelagem
- Cada tabela descreve uma coisa; chave primária sempre.
- Relação um-para-muitos com chave estrangeira; muitos-para-muitos com tabela de ligação.
- Dinheiro em inteiro (centavos) ou `NUMERIC`, nunca ponto flutuante.
- Data e hora em ISO 8601 ou UTC.

## Consulta segura e rápida

| Regra | Motivo |
|---|---|
| parâmetros (`?` ou `%s`), nunca texto concatenado | evita injeção de SQL |
| índice nas colunas de filtro e junção | evita varrer a tabela |
| `EXPLAIN QUERY PLAN` quando lento | mostra se o índice é usado |
| escrever várias linhas numa transação | mais rápido e tudo ou nada |
| `LIMIT` em listagens | não trazer a tabela inteira |

## SQLite
- `PRAGMA foreign_keys=ON` em cada conexão.
- `journal_mode=WAL` para ler enquanto escreve.
- Backup com a API de backup ou cópia com o banco fechado.
