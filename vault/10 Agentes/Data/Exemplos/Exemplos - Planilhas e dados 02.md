---
tipo: exemplos-de-pedidos
responde: DATA
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Planilhas e dados 02

Agente: [[Data Agent]] · Parte 2 de 4.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| faz um excel de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faz um excel de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faz um excel de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faz um excel de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faz um excel de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faz um excel de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faz uma planilha para controlar despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faz uma planilha para controlar vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faz uma planilha para controlar clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faz uma planilha para controlar notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faz uma planilha para controlar horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faz uma planilha para controlar finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faz uma planilha para controlar contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faz uma planilha para controlar contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faz uma planilha para controlar folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faz uma planilha para controlar lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faz uma planilha para controlar cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faz uma planilha para controlar treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faz uma planilha para controlar manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faz uma planilha para controlar abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faz uma planilha para controlar metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faz uma planilha para controlar tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faz uma planilha para controlar assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faz uma planilha para controlar viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faz uma planilha para controlar presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faz uma planilha para controlar patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faz uma planilha para controlar doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faz uma planilha para controlar campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faça uma planilha de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faça uma planilha de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faça uma planilha de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faça uma planilha de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faça uma planilha de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faça uma planilha de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faça uma planilha de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faça uma planilha de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faça uma planilha de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faça uma planilha de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faça uma planilha de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faça uma planilha de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faça uma planilha de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faça uma planilha de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faça uma planilha de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faça uma planilha de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faça uma planilha de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faça uma planilha de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faça uma planilha de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faça uma planilha de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faça uma planilha de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faça uma planilha de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faça uma tabela de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faça uma tabela de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faça uma tabela de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faça uma tabela de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faça uma tabela de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faça uma tabela de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faça uma tabela de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faça uma tabela de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faça uma tabela de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faça uma tabela de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faça uma tabela de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faça uma tabela de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faça uma tabela de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faça uma tabela de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faça uma tabela de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faça uma tabela de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faça uma tabela de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faça uma tabela de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faça uma tabela de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faça uma tabela de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faça uma tabela de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faça um controle de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faça um controle de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faça um controle de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faça um controle de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faça um controle de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faça um controle de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faça um controle de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faça um controle de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faça um controle de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faça um controle de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faça um controle de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faça um controle de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faça um controle de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faça um controle de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faça um controle de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faça um controle de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faça um controle de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faça um controle de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faça um controle de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faça um controle de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faça um controle de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faça um controle de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faça um excel de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faça um excel de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faça um excel de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faça um excel de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faça um excel de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faça um excel de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faça um excel de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faça um excel de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faça um excel de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faça um excel de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faça um excel de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faça um excel de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faça um excel de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faça um excel de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faça um excel de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faça um excel de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faça um excel de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faça um excel de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faça um excel de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faça um excel de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faça um excel de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faça um excel de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faça uma planilha para controlar despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faça uma planilha para controlar vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faça uma planilha para controlar clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faça uma planilha para controlar notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faça uma planilha para controlar horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faça uma planilha para controlar finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faça uma planilha para controlar contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faça uma planilha para controlar contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faça uma planilha para controlar folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faça uma planilha para controlar lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faça uma planilha para controlar cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faça uma planilha para controlar treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faça uma planilha para controlar cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faça uma planilha para controlar abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faça uma planilha para controlar metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faça uma planilha para controlar tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faça uma planilha para controlar assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faça uma planilha para controlar viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faça uma planilha para controlar presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faça uma planilha para controlar pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faça uma planilha para controlar doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faça uma planilha para controlar campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monta uma planilha de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monta uma planilha de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monta uma planilha de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monta uma planilha de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monta uma planilha de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monta uma planilha de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monta uma planilha de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monta uma planilha de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monta uma planilha de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monta uma planilha de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monta uma planilha de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monta uma planilha de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monta uma planilha de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monta uma planilha de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monta uma planilha de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monta uma planilha de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monta uma planilha de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monta uma planilha de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monta uma planilha de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monta uma planilha de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monta uma planilha de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monta uma planilha de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monta uma tabela de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monta uma tabela de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monta uma tabela de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monta uma tabela de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monta uma tabela de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monta uma tabela de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monta uma tabela de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monta uma tabela de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monta uma tabela de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monta uma tabela de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monta uma tabela de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monta uma tabela de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monta uma tabela de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monta uma tabela de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monta uma tabela de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monta uma tabela de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monta uma tabela de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monta uma tabela de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monta uma tabela de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monta uma tabela de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monta uma tabela de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monta um controle de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monta um controle de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monta um controle de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monta um controle de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monta um controle de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monta um controle de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monta um controle de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monta um controle de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monta um controle de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monta um controle de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monta um controle de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monta um controle de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monta um controle de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monta um controle de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monta um controle de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monta um controle de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monta um controle de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monta um controle de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monta um controle de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monta um controle de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monta um controle de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monta um controle de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monta um excel de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monta um excel de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monta um excel de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monta um excel de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monta um excel de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monta um excel de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monta um excel de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monta um excel de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monta um excel de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monta um excel de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monta um excel de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monta um excel de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monta um excel de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monta um excel de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monta um excel de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monta um excel de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monta um excel de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monta um excel de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monta um excel de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monta um excel de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monta um excel de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monta um excel de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monta uma planilha para controlar despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monta uma planilha para controlar vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monta uma planilha para controlar clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monta uma planilha para controlar notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monta uma planilha para controlar horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monta uma planilha para controlar orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monta uma planilha para controlar contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monta uma planilha para controlar contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monta uma planilha para controlar folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monta uma planilha para controlar lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monta uma planilha para controlar cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monta uma planilha para controlar treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monta uma planilha para controlar cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monta uma planilha para controlar abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monta uma planilha para controlar metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monta uma planilha para controlar tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monta uma planilha para controlar assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monta uma planilha para controlar viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monta uma planilha para controlar presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monta uma planilha para controlar pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monta uma planilha para controlar doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monta uma planilha para controlar campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monte uma planilha de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monte uma planilha de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monte uma planilha de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monte uma planilha de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monte uma planilha de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monte uma planilha de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monte uma planilha de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monte uma planilha de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monte uma planilha de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monte uma planilha de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monte uma planilha de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monte uma planilha de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| monte uma planilha de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monte uma planilha de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monte uma planilha de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monte uma planilha de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| monte uma planilha de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monte uma planilha de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monte uma planilha de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| monte uma planilha de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monte uma planilha de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monte uma planilha de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monte uma tabela de despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| monte uma tabela de estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monte uma tabela de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monte uma tabela de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| monte uma tabela de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monte uma tabela de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monte uma tabela de contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monte uma tabela de contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| monte uma tabela de comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monte uma tabela de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| monte uma tabela de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| monte uma tabela de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| monte uma tabela de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| monte uma tabela de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| monte uma tabela de metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| monte uma tabela de fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| monte uma tabela de assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| monte uma tabela de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| monte uma tabela de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| monte uma tabela de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| monte uma tabela de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| monte uma tabela de campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| monte um controle de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| monte um controle de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| monte um controle de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| monte um controle de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| monte um controle de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| monte um controle de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| monte um controle de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| monte um controle de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| monte um controle de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| monte um controle de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
