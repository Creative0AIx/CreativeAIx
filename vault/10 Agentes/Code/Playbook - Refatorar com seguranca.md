---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: refatorar limpar organizar modulos duplicado legivel
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Refatorar com seguranca

Agente: [[Code Agent]]

## Caminho
Ler o projeto inteiro, escrever o que o código faz hoje, mudar em passos pequenos preservando nomes públicos e saídas; separar leitura, regra e saída em funções. Testes antes da mudança quando não houver.

## Cenários
- Script de 300 linhas num arquivo: entrada.py, regras.py, saida.py e main.py fino.
- Três blocos quase iguais: uma função com parâmetro só se os três mudam juntos.
- Variáveis globais: passar como argumento e devolver o resultado.

## Se der errado
- Não trocar biblioteca nem estilo sem pedido.
- Se o comportamento precisar mudar, dizer antes.

## Prova final
- Mesma entrada produz a mesma saída descrita; lista do que foi movido e do que não mudou.
