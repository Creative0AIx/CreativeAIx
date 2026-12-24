---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: git commit branch merge conflito versao
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de Git

Agente: [[Code Agent]]

## Fluxo do dia a dia

| Momento | Comando | Para quê |
|---|---|---|
| antes de começar | git status | saber se há trabalho não salvo |
| entender o histórico | git log --oneline -n 15 | ver o que mudou por último |
| mudança arriscada | git switch -c nome-do-branch | isolar do principal |
| conferir antes de salvar | git diff e git diff --staged | só entra o que foi pedido |
| salvar | git commit -m "Corrige cálculo do total" | mensagem no imperativo, uma mudança por commit |
| atualizar | git fetch e depois git pull | ver o que chegou antes de misturar |

## Situações e saída

| Situação | Saída segura |
|---|---|
| conflito de merge | abrir o arquivo, escolher o conteúdo certo entre os marcadores, testar e concluir |
| commit no branch errado | git switch para o certo e git cherry-pick do commit |
| mensagem errada no último commit ainda não enviado | git commit --amend |
| desfazer um commit já publicado | git revert, que cria um commit novo |
| arquivo grande ou segredo commitado | parar, avisar e trocar o segredo |

## Nunca sem pedido explícito

- Publicar (git push), forçar envio (--force), apagar branch ou descartar mudanças.
- git reset --hard apaga trabalho não commitado.
