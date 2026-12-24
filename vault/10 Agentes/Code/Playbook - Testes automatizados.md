---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: teste testes unittest pytest cobertura casos validar
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Testes automatizados

Agente: [[Code Agent]]

## Caminho
Testar comportamento, não implementação: caso feliz, entrada vazia, valor inválido, limite e erro esperado. unittest ou pytest num arquivo tests/; dados de exemplo pequenos dentro do teste.

## Cenários
- Função que soma valores: vírgula decimal, ponto de milhar, texto vazio, 'abc', 'inf' e 'nan'.
- CLI: argumento ausente sai com código diferente de zero e mensagem clara.
- Leitura de arquivo: inexistente, vazio e com cabeçalho diferente.
- Regra de negócio que mudou: atualizar o teste primeiro e explicar a mudança.

## Se der errado
- Teste que depende da data de hoje: injetar a data.
- Teste que escreve no disco: usar pasta temporária.

## Prova final
- Arquivos de teste entregues e marcados como não executados, com o comando para rodar.
