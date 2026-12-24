---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: erro traceback exception bug corrigir falha stack
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Depurar erro e stack trace

Agente: [[Code Agent]]

## Caminho
Ler a mensagem inteira e a última linha do traceback; abrir o arquivo citado no projeto da conversa; corrigir só a causa com edit_project; conferir sintaxe. Sem o erro exato, pedir o texto.

## Cenários
- KeyError em dicionário: conferir a chave antes e dizer qual linha do arquivo de entrada falta.
- UnicodeDecodeError ao ler CSV: abrir com utf-8-sig e, se falhar, latin-1, avisando qual foi usado.
- ModuleNotFoundError: a dependência vai para requirements e o README; o app não instala pacotes.
- TypeError com None: achar quem devolve None e tratar na origem, não no ponto em que estourou.

## Se der errado
- Não esconder com except genérico.
- Se o erro persistir, mostrar o que mudou e o que ainda falta.

## Prova final
- Arquivo relido, sintaxe conferida e a causa escrita em uma frase; execução marcada como não feita.
