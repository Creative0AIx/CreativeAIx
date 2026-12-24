---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: engenharia requisitos revisao testes manutencao qualidade versao legivel
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de engenharia de software

Agente: [[Code Agent]]

## Antes de escrever
- Requisito verificável: o que entra, o que sai, o que acontece no erro.
- Leia o código que já existe e siga o estilo e os nomes dele.
- A menor mudança coerente que resolve o problema.

## Código que se mantém

| Sintoma | Correção |
|---|---|
| função que faz três coisas | dividir pela intenção, com nome que diz o que faz |
| mesma regra copiada em dois lugares | uma função, um lugar |
| número mágico | constante nomeada |
| erro engolido em `except: pass` | tratar o erro esperado e deixar o resto aparecer |
| comentário explicando o óbvio | nome melhor; comente só o porquê |

## Revisão
1. Comportamento: casos de borda (vazio, muito grande, duplicado, sem permissão).
2. Segurança: entrada de usuário chegando em comando, SQL, HTML ou caminho.
3. Dados: migração compatível, nada apagado sem cópia.
4. Testes que falhariam sem a mudança.

## Entregar
- Diga o que foi feito, onde está e o que não foi testado.
