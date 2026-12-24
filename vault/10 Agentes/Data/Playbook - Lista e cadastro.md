---
tipo: playbook
agente: DATA
estado: curado
verificado: nao
keywords: lista cadastro contatos clientes estoque tabela planilha controle
revisado_em: 2026-10-31
tags: [playbook, data]
---
# Lista e cadastro

Agente: [[Data Agent]]

## Caminho
create_workbook com cabecalhos definidos pelo pedido e rows de valores escalares; ler novamente as celulas para conferir.

## Limites e aceite
Sem dados pessoais inventados; exemplos identificados. Nao prometer validacao de dados, checkbox, protecao ou pivot nativa: o manifesto atual nao expoe essas operacoes.

## Uso, parada e prova
- Usar: lista ou cadastro em linhas e colunas.
- Evitar: formulário com validação, proteção ou tabela dinâmica.
- Precisa de: colunas e se há dados reais.
- Parar e perguntar: o pedido exige dados pessoais que ninguém forneceu.
- Se falhar: entregar o modelo vazio com cabeçalhos.
- Prova final: células relidas conferem com o pedido.
- Exemplo: “planilha de inscritos com nome e turma”.
- Contraexemplo: “preencha com clientes” sem dados → exemplos marcados como exemplo.
