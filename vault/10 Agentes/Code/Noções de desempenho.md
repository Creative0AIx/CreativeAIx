---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: desempenho lento travando otimizar memoria cpu carregamento medir perfil
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de desempenho

Agente: [[Code Agent]]

## Método
1. Reproduzir com o mesmo tamanho de dado.
2. Medir (cronômetro, perfil, aba Rede e Desempenho do navegador).
3. Mudar uma coisa e medir de novo.

## Onde costuma estar o problema

| Sintoma | Suspeito | Correção |
|---|---|---|
| lento com muitos itens | laço dentro de laço | dicionário ou índice |
| muitas chamadas ao banco | consulta por item (N+1) | buscar em lote |
| tela congela | trabalho na thread da interface | outra thread, Worker ou dividir em fatias |
| página demora a abrir | imagem e script grandes | comprimir, carregar depois |
| memória cresce | referências guardadas, ouvintes não removidos | limpar no desmonte |

## Metas na web
- Maior conteúdo visível (LCP) até 2,5 s.
- Resposta à interação (INP) até 200 ms.
- Deslocamento de layout (CLS) até 0,1.
