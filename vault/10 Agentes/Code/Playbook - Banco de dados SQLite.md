---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: sqlite banco dados sql tabela crud salvar registros
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Banco de dados SQLite

Agente: [[Code Agent]]

## Caminho
sqlite3 da biblioteca padrão; criar tabelas com IF NOT EXISTS; consultas com parâmetros '?', nunca texto montado; transação por operação; arquivo do banco dentro do projeto.

## Cenários
- Cadastro de clientes: id, nome, contato e criado_em.
- Estoque: produto e movimentações separados; saldo é soma, não campo editado.
- Importar CSV: validar linha a linha e relatar rejeitadas.

## Se der errado
- 'database is locked': fechar conexões com with.
- Mudança de esquema: versão no PRAGMA user_version.

## Prova final
- Esquema no README e operações cobertas por teste não executado.
