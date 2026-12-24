---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: cli argparse linha comando terminal argumentos script ferramenta
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Programa de linha de comando

Agente: [[Code Agent]]

## Caminho
argparse com --help, caminho de entrada obrigatório, saída opcional e --simular quando mudar arquivos. Código de saída 0 só no sucesso; mensagens de erro no stderr.

## Cenários
- Somar despesas por categoria de um CSV e gravar resumo.csv.
- Renomear fotos por data com --simular como padrão.
- Converter JSON em tabela com cabeçalho ordenado.

## Se der errado
- Caminho com espaços: usar pathlib, nunca concatenar texto.
- Arquivo de saída existente: pedir --sobrescrever.

## Prova final
- README com exemplo de comando e saída esperada; o programa não foi executado pelo agente.
