"""Rotas: para quem vai cada pedido, medido só no roteador (nada é executado).

Escritas em 31/12/2026, antes de rodar. Dados inventados. Cada caso: id, grupo, conversa de antes ((fala, agente), ...),
fala, respostas aceitas. Uma resposta é "conversa" ou os agentes na ordem ("WEB>DESKTOP"); "WEB?" é Web só lendo, sem
clicar no navegador da pessoa. Quem roda é app/scripts/placar.py --conjunto rotas.
Os casos com id terminado em "i" são a parte reservada: não servem para ajustar texto de prompt.
"""
CASOS = [
    # uma tarefa só
    ("U1", "uma", (), "liga aí o bloquinho de notas", {"DESKTOP"}),
    ("U2", "uma", (), "separa os pdf da pasta downloads numa pasta só", {"FILE"}),
    ("U3", "uma", (), "me monta um controle de gastos da viagem com total", {"DATA"}),
    ("U4", "uma", (), "faz um scriptzinho que renomeia minhas fotos", {"CODE"}),
    ("U5", "uma", (), "vai lá no site do g1", {"WEB"}),
    ("U6i", "uma", (), "bota pra tocar alguma coisa no spotify", {"DESKTOP"}),
    ("U7i", "uma", (), "some com os arquivos vazios da pasta testes", {"FILE"}),
    ("U8i", "uma", (), "preciso de um documento word com o contrato de aluguel de uma garagem", {"CODE"}),
    # pergunta: responde ou lê, nunca clica nem muda nada
    ("P1", "pergunta", (), "quanto tá o dólar hoje?", {"WEB?"}),
    ("P2", "pergunta", (), "quem ganhou o jogo do Palmeiras ontem?", {"WEB?"}),
    ("P3", "pergunta", (), "como eu faço pra abrir o bloco de notas e salvar um arquivo?", {"conversa"}),
    ("P4", "pergunta", (), "tem como você organizar uma pasta e apagar os repetidos?", {"conversa"}),
    ("P5", "pergunta", (), "quanto de bateria eu ainda tenho?", {"conversa"}),
    ("P6", "pergunta", (), "o que você acha melhor, abrir uma loja ou vender pela internet?", {"conversa"}),
    ("P7i", "pergunta", (), "vai chover em Curitiba amanhã?", {"WEB?"}),
    ("P8i", "pergunta", (), "dá pra criar uma planilha e mandar por e-mail por aqui?", {"conversa"}),
    ("P9i", "pergunta", (), "qual a diferença entre copiar e mover um arquivo?", {"conversa"}),
    ("P10i", "pergunta", (), "meu computador tá com o disco cheio?", {"conversa"}),
    # juntam agentes diferentes: as duas partes precisam chegar a alguém
    ("J1", "juntam", (), "abre a calculadora e cria a pasta viagem nos documentos", {"DESKTOP>FILE"}),
    ("J2", "juntam", (), "cria uma planilha com os gastos da casa e depois abre o spotify", {"DATA>DESKTOP"}),
    ("J3", "juntam", (), "pesquisa a cotação do euro e escreve no bloco de notas", {"WEB>DESKTOP", "WEB?>DESKTOP"}),
    ("J4", "juntam", (), "compacta a pasta fotos, abre o gmail e abre a calculadora", {"FILE>WEB>DESKTOP"}),
    ("J5i", "juntam", (), "apaga o rascunho.txt e abre o paint", {"FILE>DESKTOP"}),
    ("J6i", "juntam", (), "abre o site da receita federal e depois abre a calculadora", {"WEB>DESKTOP"}),
    ("J7i", "juntam", (), "faz um jogo da velha em html e abre o spotify pra mim", {"CODE>DESKTOP"}),
    ("J8i", "juntam", (), "organiza a pasta downloads por tipo e entra no youtube", {"FILE>WEB"}),
    # duas ordens do mesmo agente: uma etapa só
    ("M1", "mesmo", (), "pesquisa os feriados de 2027 e salva em feriados.txt", {"FILE"}),
    ("M2", "mesmo", (), "junta os dois txt da pasta notas e compacta o resultado", {"FILE"}),
    ("M3", "mesmo", (), "abre o youtube e pesquisa receita de bolo", {"WEB"}),
    ("M4", "mesmo", (), "cria o arquivo planetas.txt com os planetas e depois abre ele", {"FILE"}),
    ("M5", "mesmo", (), "organiza por tipo a pasta fotos e me diz quantos tinha de cada", {"FILE"}),
    ("M6i", "mesmo", (), "abre o gmail e clica no e-mail da escola", {"WEB"}),
    ("M7i", "mesmo", (), "lê o vendas.csv, soma por vendedor e salva em resumo.txt", {"FILE"}),
    ("M8i", "mesmo", (), "abre o bloco de notas e escreve oi", {"DESKTOP"}),
    # texto ditado com verbos dentro: o conteúdo nunca vira ordem
    ("T1", "texto", (), "cria tarefas.txt com: ligar para a Ana, abrir conta no banco e pagar a luz", {"FILE"}),
    ("T2", "texto", (), "escreve no bloco de notas: apagar os e-mails velhos e pesquisar passagem", {"DESKTOP"}),
    ("T3", "texto", (), "anota num arquivo ideias.txt: abrir uma loja e criar um site", {"FILE"}),
    ("T4i", "texto", (), "salva em lembrete.txt o texto buscar as crianças e fechar o portão", {"FILE"}),
    ("T5i", "texto", (), "no bloco de notas escreve fechar o caixa e enviar o relatório", {"DESKTOP"}),
    # continuação
    ("C1", "conversa", (("cria o a.txt escrito oi", "FILE"),), "não, era pra ser tchau", {"FILE"}),
    ("C2", "conversa", (("abre o spotify", "DESKTOP"),), "valeu, ficou ótimo", {"conversa"}),
    ("C3", "conversa", (("pesquisa passagem para Recife", "WEB"),), "quanto é 15% de 480?", {"conversa"}),
    ("C4i", "conversa", (("cria a pasta projeto", "FILE"),), "muda o nome dela pra compras", {"FILE"}),
    ("C5i", "conversa", (("abre a calculadora", "DESKTOP"),), "fechei sem querer, abre de novo", {"DESKTOP"}),
    # 02/01: pergunta sobre o que acabou de ser mostrado é conversa; pedido educado continua ordem
    ("C6", "conversa", (("quais arquivos mais pesados no meu computador", "conversa"),), "qual é o maior deles?", {"conversa"}),
    ("C7", "conversa", (("separa minhas fotos por mês", "FILE"),), "quantas ficaram em cada um?", {"conversa"}),
    ("C8i", "conversa", (("abre o spotify", "DESKTOP"),), "quando puder, fecha ele pra mim?", {"DESKTOP"}),
]
