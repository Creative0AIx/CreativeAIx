---
tipo: nocao
agente: EXTCODE
estado: curado
verificado: nao
keywords: revisar diff claude codex resultado testes alteracoes conferir entrega
revisado_em: 2026-12-23
tags: [nocao, extcode]
---
# Noções de revisão de código delegado

Agente: [[ExtCode Agent]]

## Depois que o agente externo termina
1. Ver a lista de arquivos alterados: algo fora do pedido?
2. Conferir se os testes rodaram de verdade e o resultado.
3. Procurar segredo, caminho absoluto da máquina e arquivo gerado versionado.
4. Ler o diff das partes de risco: apagar, migrar, autenticação, execução de comando.

## Relatar
- O que mudou, o que foi verificado e o que ficou pendente, sem copiar a saída inteira.

## Limites
- Commit, push e publicação só quando a pessoa pede.
