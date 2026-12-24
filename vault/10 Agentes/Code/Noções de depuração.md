---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: depurar erro bug excecao traceback log nao funciona quebrou investigar
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de depuração

Agente: [[Code Agent]]

## Sequência
1. Ler a mensagem inteira: a última linha do traceback diz o tipo; a linha do seu arquivo diz onde.
2. Reproduzir com o menor caso possível.
3. Conferir o que mudou desde quando funcionava.
4. Formar uma hipótese e testar uma coisa por vez.
5. Corrigir a causa, não só o sintoma, e deixar um teste que falhava antes.

## Erros frequentes

| Erro | Olhar |
|---|---|
| `KeyError` / `undefined is not a function` | dado veio diferente do esperado: imprimir o que chegou |
| `NoneType has no attribute` | função que deveria devolver algo devolveu nada |
| `UnicodeDecodeError` | abrir com `encoding="utf-8"` |
| `ModuleNotFoundError` | ambiente virtual errado ou pacote não instalado |
| CORS no navegador | o servidor precisa autorizar a origem |
| funciona só na minha máquina | versão, variável de ambiente ou caminho absoluto |

## Evitar
- Mudar várias coisas de uma vez.
- Capturar toda exceção para a mensagem sumir.
