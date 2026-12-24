---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: limpar duplicados padronizar corrigir dados repetidos colunas
revisado_em: 2026-12-23
tags: [playbook, data]
---
# Limpeza de dados

Agente: [[Data Agent]]

## Caminho
Definir a chave que identifica o registro; padronizar espaços, maiúsculas e datas; duplicados vão para uma aba própria, nada é apagado sem aviso.

## Cenários
- E-mails com maiúsculas diferentes são o mesmo.
- Nomes iguais com telefones diferentes não são duplicata certa.

## Se der errado
- Sem chave clara: perguntar qual coluna identifica.

## Prova final
- Abas Limpos e Duplicados somam o total original.
