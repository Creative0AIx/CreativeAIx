---
tipo: exemplos-de-pedidos
responde: DATA
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Planilhas e dados 03

Agente: [[Data Agent]] · Parte 3 de 4.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| monte um controle de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monte um controle de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monte um controle de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monte um controle de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monte um controle de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monte um controle de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monte um controle de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monte um controle de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monte um controle de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monte um controle de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monte um controle de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monte um excel de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monte um excel de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monte um excel de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monte um excel de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monte um excel de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monte um excel de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monte um excel de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monte um excel de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monte um excel de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monte um excel de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monte um excel de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monte um excel de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monte um excel de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monte um excel de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monte um excel de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monte um excel de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monte um excel de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monte um excel de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monte um excel de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monte um excel de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monte um excel de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monte um excel de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monte uma planilha para controlar despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monte uma planilha para controlar vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monte uma planilha para controlar estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monte uma planilha para controlar notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monte uma planilha para controlar horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monte uma planilha para controlar orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monte uma planilha para controlar contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monte uma planilha para controlar contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monte uma planilha para controlar folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monte uma planilha para controlar comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monte uma planilha para controlar cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monte uma planilha para controlar treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monte uma planilha para controlar cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monte uma planilha para controlar abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monte uma planilha para controlar metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monte uma planilha para controlar tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monte uma planilha para controlar fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monte uma planilha para controlar viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monte uma planilha para controlar presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monte uma planilha para controlar pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monte uma planilha para controlar doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monte uma planilha para controlar campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| gera uma planilha de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| gera uma planilha de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| gera uma planilha de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| gera uma planilha de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| gera uma planilha de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| gera uma planilha de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| gera uma planilha de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| gera uma planilha de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| gera uma planilha de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| gera uma planilha de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| gera uma planilha de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| gera uma planilha de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| gera uma planilha de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| gera uma planilha de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| gera uma planilha de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| gera uma planilha de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| gera uma planilha de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| gera uma planilha de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| gera uma planilha de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| gera uma planilha de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| gera uma planilha de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| gera uma planilha de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| gera uma tabela de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| gera uma tabela de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| gera uma tabela de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| gera uma tabela de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| gera uma tabela de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| gera uma tabela de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| gera uma tabela de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| gera uma tabela de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| gera uma tabela de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| gera uma tabela de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| gera uma tabela de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| gera uma tabela de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| gera uma tabela de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| gera uma tabela de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| gera uma tabela de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| gera uma tabela de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| gera uma tabela de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| gera uma tabela de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| gera uma tabela de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| gera uma tabela de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| gera uma tabela de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| gera uma tabela de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| gera um controle de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| gera um controle de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| gera um controle de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| gera um controle de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| gera um controle de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| gera um controle de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| gera um controle de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| gera um controle de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| gera um controle de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| gera um controle de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| gera um controle de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| gera um controle de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| gera um controle de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| gera um controle de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| gera um controle de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| gera um controle de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| gera um controle de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| gera um controle de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| gera um controle de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| gera um controle de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| gera um controle de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| gera um excel de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| gera um excel de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| gera um excel de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| gera um excel de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| gera um excel de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| gera um excel de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| gera um excel de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| gera um excel de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| gera um excel de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| gera um excel de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| gera um excel de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| gera um excel de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| gera um excel de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| gera um excel de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| gera um excel de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| gera um excel de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| gera um excel de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| gera um excel de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| gera um excel de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| gera um excel de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| gera um excel de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| gera um excel de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| gera uma planilha para controlar despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| gera uma planilha para controlar vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| gera uma planilha para controlar estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| gera uma planilha para controlar notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| gera uma planilha para controlar horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| gera uma planilha para controlar orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| gera uma planilha para controlar finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| gera uma planilha para controlar contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| gera uma planilha para controlar folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| gera uma planilha para controlar comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| gera uma planilha para controlar cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| gera uma planilha para controlar treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| gera uma planilha para controlar cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| gera uma planilha para controlar manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| gera uma planilha para controlar metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| gera uma planilha para controlar tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| gera uma planilha para controlar fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| gera uma planilha para controlar viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| gera uma planilha para controlar presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| gera uma planilha para controlar pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| gera uma planilha para controlar patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| gera uma planilha para controlar campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| quero uma planilha de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| quero uma planilha de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| quero uma planilha de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| quero uma planilha de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| quero uma planilha de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| quero uma planilha de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| quero uma planilha de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| quero uma planilha de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| quero uma planilha de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| quero uma planilha de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| quero uma planilha de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| quero uma planilha de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| quero uma planilha de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| quero uma planilha de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| quero uma planilha de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| quero uma planilha de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| quero uma planilha de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| quero uma planilha de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| quero uma planilha de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| quero uma planilha de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| quero uma planilha de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| quero uma planilha de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| quero uma tabela de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| quero uma tabela de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| quero uma tabela de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| quero uma tabela de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| quero uma tabela de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| quero uma tabela de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| quero uma tabela de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| quero uma tabela de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| quero uma tabela de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| quero uma tabela de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| quero uma tabela de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| quero uma tabela de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| quero uma tabela de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| quero uma tabela de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| quero uma tabela de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| quero uma tabela de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| quero uma tabela de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| quero uma tabela de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| quero uma tabela de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| quero uma tabela de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| quero uma tabela de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| quero uma tabela de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| quero um controle de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| quero um controle de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| quero um controle de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| quero um controle de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| quero um controle de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| quero um controle de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| quero um controle de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| quero um controle de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| quero um controle de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| quero um controle de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| quero um controle de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| quero um controle de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| quero um controle de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| quero um controle de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| quero um controle de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| quero um controle de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| quero um controle de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| quero um controle de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| quero um controle de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| quero um controle de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| quero um controle de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| quero um controle de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| quero um excel de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| quero um excel de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| quero um excel de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| quero um excel de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| quero um excel de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| quero um excel de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| quero um excel de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| quero um excel de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| quero um excel de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| quero um excel de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| quero um excel de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| quero um excel de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| quero um excel de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| quero um excel de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| quero um excel de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| quero um excel de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| quero um excel de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| quero um excel de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| quero um excel de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| quero um excel de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| quero um excel de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| quero uma planilha para controlar despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| quero uma planilha para controlar vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| quero uma planilha para controlar estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| quero uma planilha para controlar clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| quero uma planilha para controlar horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| quero uma planilha para controlar orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| quero uma planilha para controlar finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| quero uma planilha para controlar contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| quero uma planilha para controlar folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| quero uma planilha para controlar comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| quero uma planilha para controlar lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| quero uma planilha para controlar treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| quero uma planilha para controlar cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| quero uma planilha para controlar manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| quero uma planilha para controlar metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| quero uma planilha para controlar tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| quero uma planilha para controlar fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| quero uma planilha para controlar assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| quero uma planilha para controlar presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| quero uma planilha para controlar pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| quero uma planilha para controlar patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| quero uma planilha para controlar campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| preciso de uma planilha de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| preciso de uma planilha de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| preciso de uma planilha de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| preciso de uma planilha de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| preciso de uma planilha de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| preciso de uma planilha de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| preciso de uma planilha de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| preciso de uma planilha de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| preciso de uma planilha de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| preciso de uma planilha de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| preciso de uma planilha de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| preciso de uma planilha de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| preciso de uma planilha de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| preciso de uma planilha de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| preciso de uma planilha de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| preciso de uma planilha de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| preciso de uma planilha de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| preciso de uma planilha de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| preciso de uma planilha de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| preciso de uma planilha de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| preciso de uma planilha de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| preciso de uma planilha de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| preciso de uma tabela de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| preciso de uma tabela de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| preciso de uma tabela de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| preciso de uma tabela de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| preciso de uma tabela de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
