---
tipo: exemplos-de-pedidos
responde: DATA
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Planilhas e dados 01

Agente: [[Data Agent]] · Parte 1 de 4.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| cria uma planilha de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| cria uma planilha de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| cria uma planilha de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| cria uma planilha de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| cria uma planilha de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| cria uma planilha de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| cria uma planilha de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| cria uma planilha de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| cria uma planilha de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| cria uma planilha de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| cria uma planilha de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| cria uma planilha de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| cria uma planilha de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| cria uma planilha de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| cria uma planilha de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| cria uma planilha de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| cria uma planilha de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| cria uma planilha de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| cria uma planilha de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| cria uma planilha de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| cria uma planilha de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| cria uma planilha de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| cria uma tabela de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| cria uma tabela de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| cria uma tabela de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| cria uma tabela de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| cria uma tabela de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| cria uma tabela de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| cria uma tabela de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| cria uma tabela de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| cria uma tabela de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| cria uma tabela de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| cria uma tabela de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| cria uma tabela de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| cria uma tabela de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| cria uma tabela de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| cria uma tabela de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| cria uma tabela de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| cria uma tabela de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| cria uma tabela de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| cria uma tabela de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| cria uma tabela de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| cria uma tabela de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| cria uma tabela de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| cria um controle de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| cria um controle de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| cria um controle de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| cria um controle de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| cria um controle de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| cria um controle de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| cria um controle de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| cria um controle de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| cria um controle de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| cria um controle de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| cria um controle de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| cria um controle de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| cria um controle de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| cria um controle de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| cria um controle de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| cria um controle de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| cria um controle de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| cria um controle de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| cria um controle de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| cria um controle de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| cria um controle de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| cria um controle de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| cria um excel de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| cria um excel de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| cria um excel de clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| cria um excel de notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| cria um excel de horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| cria um excel de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| cria um excel de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| cria um excel de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| cria um excel de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| cria um excel de lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| cria um excel de cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| cria um excel de treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| cria um excel de manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| cria um excel de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| cria um excel de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| cria um excel de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| cria um excel de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| cria um excel de viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| cria um excel de presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| cria um excel de patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| cria um excel de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| cria um excel de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| cria uma planilha para controlar despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| cria uma planilha para controlar estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| cria uma planilha para controlar clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| cria uma planilha para controlar notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| cria uma planilha para controlar orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| cria uma planilha para controlar finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| cria uma planilha para controlar contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| cria uma planilha para controlar contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| cria uma planilha para controlar comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| cria uma planilha para controlar lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| cria uma planilha para controlar cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| cria uma planilha para controlar cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| cria uma planilha para controlar manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| cria uma planilha para controlar abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| cria uma planilha para controlar metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| cria uma planilha para controlar fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| cria uma planilha para controlar assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| cria uma planilha para controlar viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| cria uma planilha para controlar pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| cria uma planilha para controlar patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| cria uma planilha para controlar doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| cria uma planilha para controlar campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| crie uma planilha de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| crie uma planilha de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| crie uma planilha de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| crie uma planilha de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| crie uma planilha de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| crie uma planilha de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| crie uma planilha de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| crie uma planilha de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| crie uma planilha de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| crie uma planilha de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| crie uma planilha de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| crie uma planilha de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| crie uma planilha de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| crie uma planilha de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| crie uma planilha de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| crie uma planilha de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| crie uma planilha de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| crie uma planilha de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| crie uma planilha de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| crie uma planilha de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| crie uma planilha de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| crie uma tabela de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| crie uma tabela de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| crie uma tabela de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| crie uma tabela de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| crie uma tabela de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| crie uma tabela de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| crie uma tabela de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| crie uma tabela de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| crie uma tabela de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| crie uma tabela de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| crie uma tabela de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| crie uma tabela de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| crie uma tabela de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| crie uma tabela de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| crie uma tabela de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| crie uma tabela de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| crie uma tabela de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| crie uma tabela de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| crie uma tabela de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| crie uma tabela de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| crie uma tabela de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| crie uma tabela de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| crie um controle de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| crie um controle de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| crie um controle de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| crie um controle de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| crie um controle de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| crie um controle de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| crie um controle de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| crie um controle de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| crie um controle de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| crie um controle de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| crie um controle de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| crie um controle de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| crie um controle de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| crie um controle de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| crie um controle de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| crie um controle de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| crie um controle de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| crie um controle de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| crie um controle de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| crie um controle de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| crie um controle de doações | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| crie um controle de campeonato pra mim | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| crie um excel de despesas aí | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| crie um excel de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| crie um excel de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| crie um excel de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| crie um excel de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| crie um excel de finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| crie um excel de contas a pagar pra mim | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| crie um excel de contas a receber aí | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| crie um excel de folha de pagamento por favor | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| crie um excel de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| crie um excel de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| crie um excel de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| crie um excel de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| crie um excel de abastecimento pra mim | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| crie um excel de metas aí | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| crie um excel de tarefas da equipe por favor | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| crie um excel de assinaturas | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| crie um excel de viagem pra mim | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| crie um excel de presença aí | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| crie um excel de pedidos por favor | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| crie um excel de doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| crie um excel de campeonato aí | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| crie uma planilha para controlar despesas por favor | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| crie uma planilha para controlar estoque | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| crie uma planilha para controlar clientes pra mim | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| crie uma planilha para controlar notas dos alunos aí | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| crie uma planilha para controlar horas trabalhadas por favor | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| crie uma planilha para controlar finanças pessoais | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| crie uma planilha para controlar contas a pagar aí | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| crie uma planilha para controlar contas a receber por favor | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| crie uma planilha para controlar comissões | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| crie uma planilha para controlar lista de compras pra mim | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| crie uma planilha para controlar cronograma de estudos aí | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| crie uma planilha para controlar treinos por favor | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| crie uma planilha para controlar manutenção do carro | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| crie uma planilha para controlar abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| crie uma planilha para controlar metas por favor | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| crie uma planilha para controlar fornecedores | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| crie uma planilha para controlar assinaturas pra mim | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| crie uma planilha para controlar viagem aí | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| crie uma planilha para controlar presença por favor | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| crie uma planilha para controlar patrimônio | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| crie uma planilha para controlar doações pra mim | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| crie uma planilha para controlar campeonato por favor | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faz uma planilha de vendas | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faz uma planilha de estoque pra mim | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faz uma planilha de clientes aí | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faz uma planilha de notas dos alunos por favor | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faz uma planilha de orçamento de obra | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faz uma planilha de finanças pessoais pra mim | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faz uma planilha de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faz uma planilha de folha de pagamento | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faz uma planilha de comissões pra mim | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faz uma planilha de lista de compras aí | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faz uma planilha de cronograma de estudos por favor | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faz uma planilha de cardápio da semana | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faz uma planilha de manutenção do carro pra mim | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faz uma planilha de abastecimento aí | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faz uma planilha de tarefas da equipe | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faz uma planilha de fornecedores pra mim | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faz uma planilha de assinaturas aí | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faz uma planilha de viagem por favor | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faz uma planilha de pedidos | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faz uma planilha de patrimônio pra mim | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faz uma planilha de doações aí | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faz uma tabela de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faz uma tabela de vendas pra mim | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faz uma tabela de estoque aí | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faz uma tabela de clientes por favor | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faz uma tabela de horas trabalhadas | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faz uma tabela de orçamento de obra pra mim | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faz uma tabela de finanças pessoais aí | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faz uma tabela de contas a pagar por favor | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faz uma tabela de folha de pagamento pra mim | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faz uma tabela de comissões aí | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faz uma tabela de lista de compras por favor | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faz uma tabela de treinos | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faz uma tabela de cardápio da semana pra mim | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faz uma tabela de manutenção do carro aí | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faz uma tabela de abastecimento por favor | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faz uma tabela de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faz uma tabela de fornecedores aí | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faz uma tabela de assinaturas por favor | create_workbook colunas=Serviço, Valor mensal, Valor anual ; fórmulas==B2*12 e =SUM |
| faz uma tabela de presença | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faz uma tabela de pedidos pra mim | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faz uma tabela de patrimônio aí | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faz uma tabela de doações por favor | create_workbook colunas=Doador, Data, Valor ; fórmulas==SUM |
| faz um controle de despesas | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faz um controle de vendas aí | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faz um controle de estoque por favor | create_workbook colunas=Produto, Quantidade, Mínimo, Situação ; fórmulas==IF(B2<C2,"Repor","OK") |
| faz um controle de notas dos alunos | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faz um controle de horas trabalhadas pra mim | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faz um controle de orçamento de obra aí | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faz um controle de finanças pessoais por favor | create_workbook colunas=Mês, Receitas, Despesas, Saldo ; fórmulas==B2-C2 |
| faz um controle de contas a receber | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faz um controle de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faz um controle de comissões por favor | create_workbook colunas=Vendedor, Vendas, Percentual, Comissão ; fórmulas==B2*C2 |
| faz um controle de cronograma de estudos | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faz um controle de treinos pra mim | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faz um controle de cardápio da semana aí | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faz um controle de manutenção do carro por favor | create_workbook colunas=Data, Serviço, Km, Custo ; fórmulas==SUM |
| faz um controle de metas | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faz um controle de tarefas da equipe pra mim | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
| faz um controle de fornecedores por favor | create_workbook colunas=Nome, Produto, Contato, Preço ; fórmulas=sem fórmula |
| faz um controle de viagem | create_workbook colunas=Item, Estimado, Gasto, Diferença ; fórmulas==B2-C2 |
| faz um controle de presença pra mim | create_workbook colunas=Nome, Presenças, Faltas, Frequência ; fórmulas==B2/(B2+C2) |
| faz um controle de pedidos aí | create_workbook colunas=Número, Cliente, Valor, Status ; fórmulas==SUM |
| faz um controle de patrimônio por favor | create_workbook colunas=Bem, Aquisição, Valor ; fórmulas==SUM |
| faz um controle de campeonato | create_workbook colunas=Time, Vitórias, Empates, Pontos ; fórmulas==B2*3+C2 |
| faz um excel de despesas pra mim | create_workbook colunas=Item, Categoria, Valor ; fórmulas=total =SUM |
| faz um excel de vendas por favor | create_workbook colunas=Data, Produto, Quantidade, Preço, Total ; fórmulas==C2*D2 e =SUM |
| faz um excel de clientes | create_workbook colunas=Nome, Telefone, E-mail, Cidade ; fórmulas=sem fórmula |
| faz um excel de notas dos alunos pra mim | create_workbook colunas=Aluno, Nota 1, Nota 2, Média ; fórmulas==AVERAGE |
| faz um excel de horas trabalhadas aí | create_workbook colunas=Nome, Entrada, Saída, Horas ; fórmulas==C2-B2 e =SUM |
| faz um excel de orçamento de obra por favor | create_workbook colunas=Etapa, Material, Mão de obra, Total ; fórmulas==B2+C2 e =SUM |
| faz um excel de contas a pagar | create_workbook colunas=Conta, Vencimento, Valor, Pago ; fórmulas==SUM |
| faz um excel de contas a receber pra mim | create_workbook colunas=Cliente, Vencimento, Valor, Recebido ; fórmulas==SUM |
| faz um excel de folha de pagamento aí | create_workbook colunas=Funcionário, Salário, Descontos, Líquido ; fórmulas==B2-C2 |
| faz um excel de lista de compras | create_workbook colunas=Item, Quantidade, Preço, Subtotal ; fórmulas==B2*C2 e =SUM |
| faz um excel de cronograma de estudos pra mim | create_workbook colunas=Dia, Matéria, Horário, Feito ; fórmulas=sem fórmula |
| faz um excel de treinos aí | create_workbook colunas=Dia, Exercício, Séries, Repetições ; fórmulas=sem fórmula |
| faz um excel de cardápio da semana por favor | create_workbook colunas=Dia, Almoço, Jantar ; fórmulas=sem fórmula |
| faz um excel de abastecimento | create_workbook colunas=Data, Litros, Valor, Preço por litro ; fórmulas==C2/B2 |
| faz um excel de metas pra mim | create_workbook colunas=Meta, Prazo, Progresso ; fórmulas==AVERAGE |
| faz um excel de tarefas da equipe aí | create_workbook colunas=Tarefa, Responsável, Prazo, Status ; fórmulas==COUNTIF |
