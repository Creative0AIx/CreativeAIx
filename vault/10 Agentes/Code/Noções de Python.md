---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: python funcoes modulos arquivos excecoes tipos
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de Python

Agente: [[Code Agent]]

## Estrutura de um projeto pequeno

| Parte | Conteúdo |
|---|---|
| main.py | só monta e chama, com if __name__ == '__main__' |
| regras.py | a lógica, sem ler teclado nem arquivo, para testar fácil |
| entrada.py | leitura de arquivos, argumentos e rede |
| tests/ | um arquivo de teste por módulo de lógica |
| README.md | como instalar, rodar e testar |
| requirements.txt | dependências com versão |

## Arquivos e texto

| Situação | Jeito certo |
|---|---|
| montar caminho | pathlib.Path, nunca somar texto |
| ler e gravar texto | encoding='utf-8' sempre |
| CSV que abre no Excel | encoding='utf-8-sig' e delimitador ';' |
| não deixar arquivo pela metade | gravar num temporário e renomear |
| muitos dados | ler linha a linha |

## Erros e armadilhas

| Armadilha | Como evitar |
|---|---|
| argumento padrão mutável def f(a=[]) | usar None e criar dentro |
| comparar float com == | Decimal para dinheiro ou tolerância |
| alterar lista enquanto percorre | criar uma lista nova |
| except: pass | capturar a exceção específica e dizer o que fazer |
| data sem fuso | datetime com timezone quando cruza sistemas |
| variável de laço capturada em lambda | passar como argumento padrão |

## Biblioteca padrão que resolve

| Precisa | Use |
|---|---|
| linha de comando | argparse |
| registrar o que aconteceu | logging |
| banco local | sqlite3 com parâmetros |
| estruturas com campos | dataclasses |
| contar e agrupar | collections.Counter, defaultdict |
| testar | unittest |
