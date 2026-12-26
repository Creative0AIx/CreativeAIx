---
tipo: exemplos-de-pedidos
responde: DATA
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Planilhas e dados 04

Agente: [[Data Agent]] · Parte 4 de 4.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| preciso de uma tabela de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| preciso de uma tabela de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| preciso de uma tabela de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| preciso de uma tabela de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| preciso de uma tabela de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| preciso de uma tabela de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| preciso de uma tabela de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| preciso de uma tabela de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| preciso de uma tabela de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| preciso de uma tabela de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| preciso de uma tabela de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| preciso de uma tabela de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| preciso de uma tabela de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| preciso de uma tabela de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| preciso de uma tabela de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| preciso de uma tabela de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| preciso de uma tabela de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| preciso de um controle de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| preciso de um controle de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| preciso de um controle de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| preciso de um controle de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| preciso de um controle de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| preciso de um controle de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| preciso de um controle de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| preciso de um controle de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| preciso de um controle de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| preciso de um controle de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| preciso de um controle de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| preciso de um controle de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| preciso de um controle de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| preciso de um controle de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| preciso de um controle de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| preciso de um controle de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| preciso de um controle de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| preciso de um controle de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| preciso de um controle de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| preciso de um controle de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| preciso de um controle de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| preciso de um controle de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| preciso de um excel de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| preciso de um excel de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| preciso de um excel de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| preciso de um excel de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| preciso de um excel de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| preciso de um excel de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| preciso de um excel de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| preciso de um excel de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| preciso de um excel de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| preciso de um excel de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| preciso de um excel de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| preciso de um excel de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| preciso de um excel de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| preciso de um excel de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| preciso de um excel de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| preciso de um excel de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| preciso de um excel de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| preciso de um excel de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| preciso de um excel de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| preciso de um excel de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| preciso de um excel de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| preciso de uma planilha para controlar despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| preciso de uma planilha para controlar vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| preciso de uma planilha para controlar estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| preciso de uma planilha para controlar clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| preciso de uma planilha para controlar horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| preciso de uma planilha para controlar orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| preciso de uma planilha para controlar finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| preciso de uma planilha para controlar contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| preciso de uma planilha para controlar folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| preciso de uma planilha para controlar comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| preciso de uma planilha para controlar lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| preciso de uma planilha para controlar treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| preciso de uma planilha para controlar cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| preciso de uma planilha para controlar manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| preciso de uma planilha para controlar abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| preciso de uma planilha para controlar tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| preciso de uma planilha para controlar fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| preciso de uma planilha para controlar assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| preciso de uma planilha para controlar presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| preciso de uma planilha para controlar pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| preciso de uma planilha para controlar patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| preciso de uma planilha para controlar doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| me faz uma planilha de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| me faz uma planilha de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| me faz uma planilha de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| me faz uma planilha de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| me faz uma planilha de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| me faz uma planilha de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| me faz uma planilha de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| me faz uma planilha de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| me faz uma planilha de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| me faz uma planilha de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| me faz uma planilha de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| me faz uma planilha de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| me faz uma planilha de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| me faz uma planilha de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| me faz uma planilha de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| me faz uma planilha de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| me faz uma planilha de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| me faz uma planilha de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| me faz uma planilha de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| me faz uma planilha de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| me faz uma planilha de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| me faz uma planilha de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| me faz uma tabela de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| me faz uma tabela de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| me faz uma tabela de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| me faz uma tabela de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| me faz uma tabela de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| me faz uma tabela de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| me faz uma tabela de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| me faz uma tabela de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| me faz uma tabela de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| me faz uma tabela de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| me faz uma tabela de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| me faz uma tabela de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| me faz uma tabela de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| me faz uma tabela de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| me faz uma tabela de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| me faz uma tabela de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| me faz uma tabela de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| me faz uma tabela de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| me faz uma tabela de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| me faz uma tabela de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| me faz uma tabela de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| me faz uma tabela de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| me faz um controle de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| me faz um controle de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| me faz um controle de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| me faz um controle de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| me faz um controle de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| me faz um controle de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| me faz um controle de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| me faz um controle de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| me faz um controle de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| me faz um controle de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| me faz um controle de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| me faz um controle de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| me faz um controle de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| me faz um controle de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| me faz um controle de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| me faz um controle de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| me faz um controle de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| me faz um controle de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| me faz um controle de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| me faz um controle de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| me faz um controle de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| me faz um controle de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| me faz um excel de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| me faz um excel de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| me faz um excel de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| me faz um excel de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| me faz um excel de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| me faz um excel de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| me faz um excel de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| me faz um excel de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| me faz um excel de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| me faz um excel de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| me faz um excel de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| me faz um excel de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| me faz um excel de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| me faz um excel de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| me faz um excel de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| me faz um excel de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| me faz um excel de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| me faz um excel de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| me faz um excel de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| me faz um excel de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| me faz um excel de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| me faz um excel de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| me faz uma planilha para controlar vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| me faz uma planilha para controlar estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| me faz uma planilha para controlar clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| me faz uma planilha para controlar horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| me faz uma planilha para controlar orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| me faz uma planilha para controlar finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| me faz uma planilha para controlar contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| me faz uma planilha para controlar folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| me faz uma planilha para controlar comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| me faz uma planilha para controlar lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| me faz uma planilha para controlar treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| me faz uma planilha para controlar cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| me faz uma planilha para controlar manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| me faz uma planilha para controlar abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| me faz uma planilha para controlar tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| me faz uma planilha para controlar fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| me faz uma planilha para controlar assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| me faz uma planilha para controlar viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| me faz uma planilha para controlar pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| me faz uma planilha para controlar patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| me faz uma planilha para controlar doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| organiza uma planilha de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| organiza uma planilha de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| organiza uma planilha de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| organiza uma planilha de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| organiza uma planilha de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| organiza uma planilha de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| organiza uma planilha de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| organiza uma planilha de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| organiza uma planilha de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| organiza uma planilha de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| organiza uma planilha de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| organiza uma planilha de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| organiza uma planilha de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| organiza uma planilha de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| organiza uma planilha de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| organiza uma planilha de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| organiza uma planilha de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| organiza uma planilha de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| organiza uma planilha de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| organiza uma planilha de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| organiza uma planilha de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| organiza uma planilha de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| organiza uma tabela de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| organiza uma tabela de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| organiza uma tabela de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| organiza uma tabela de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| organiza uma tabela de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| organiza uma tabela de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| organiza uma tabela de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| organiza uma tabela de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| organiza uma tabela de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| organiza uma tabela de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| organiza uma tabela de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| organiza uma tabela de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| organiza uma tabela de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| organiza uma tabela de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| organiza uma tabela de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| organiza uma tabela de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| organiza uma tabela de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| organiza uma tabela de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| organiza uma tabela de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| organiza uma tabela de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| organiza uma tabela de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| organiza uma tabela de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| organiza um controle de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| organiza um controle de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| organiza um controle de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| organiza um controle de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| organiza um controle de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| organiza um controle de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| organiza um controle de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| organiza um controle de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| organiza um controle de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| organiza um controle de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| organiza um controle de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| organiza um controle de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| organiza um controle de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| organiza um controle de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| organiza um controle de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| organiza um controle de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| organiza um controle de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| organiza um controle de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| organiza um controle de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| organiza um controle de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| organiza um controle de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| organiza um controle de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| organiza um excel de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| organiza um excel de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| organiza um excel de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| organiza um excel de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| organiza um excel de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| organiza um excel de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| organiza um excel de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| organiza um excel de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| organiza um excel de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| organiza um excel de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| organiza um excel de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| organiza um excel de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| organiza um excel de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| organiza um excel de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| organiza um excel de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| organiza um excel de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| organiza um excel de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| organiza um excel de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| organiza um excel de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| organiza um excel de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| organiza um excel de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| organiza um excel de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| organiza uma planilha para controlar vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| organiza uma planilha para controlar estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| organiza uma planilha para controlar clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| organiza uma planilha para controlar notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| organiza uma planilha para controlar orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| organiza uma planilha para controlar finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| organiza uma planilha para controlar contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| organiza uma planilha para controlar folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| organiza uma planilha para controlar comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| organiza uma planilha para controlar lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| organiza uma planilha para controlar cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| organiza uma planilha para controlar cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| organiza uma planilha para controlar manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| organiza uma planilha para controlar abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| organiza uma planilha para controlar tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| organiza uma planilha para controlar fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| organiza uma planilha para controlar assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| organiza uma planilha para controlar viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| organiza uma planilha para controlar pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| organiza uma planilha para controlar patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| organiza uma planilha para controlar doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
