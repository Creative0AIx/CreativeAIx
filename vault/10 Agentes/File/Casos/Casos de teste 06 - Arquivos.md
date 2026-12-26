---
tipo: cenarios-de-teste
agente: FILE
estado: exemplo
verificado: nao
origem: composto de operação × situação (app/scripts/build_corpus.py)
revisado_em: 2026-12-24
tags: [casos, file]
---
# Casos de teste 06 - Arquivos

Agente: [[File Agent]] · Fontes: [[Playbook - Organizar pasta por tipo]], [[Playbook - Encontrar arquivo pelo nome ou tipo]], [[Playbook - Ler e resumir arquivo]]

Parte 6 de 6. Casos sintéticos: descrevem como decidir, ainda não foram executados. Nomes, pastas e dados são fictícios.

| ID | Pedido | Situação | Categoria | Ferramenta e parâmetros | Como agir | Por quê | Perguntar quando | Conferir | Falha possível | Recuperar |
|---|---|---|---|---|---|---|---|---|---|---|
| FILE-T-edi-pla | Abra o script C:\Exemplo\rotina.py no editor. | O plano gerado vem com uma ferramenta que o app não tem. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Recusar o passo e replanejar com as ferramentas reais. | Ferramenta inventada não executa nada. | Nenhuma ferramenta real atende. | nenhum processo do script foi iniciado | registrar o passo como feito | dizer o limite |
| FILE-T-edi-tru | Abra o script C:\Exemplo\rotina.py no editor. | A resposta do modelo chega cortada pelo limite de tamanho. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Dividir o trabalho em partes menores e não executar plano pela metade. | Plano cortado pode apagar ou mover só parte. | Dividir muda o que ela pediu. | nenhum processo do script foi iniciado | executar o JSON incompleto | gerar por etapas |
| FILE-T-edi-off | Abra o script C:\Exemplo\rotina.py no editor. | O app está sem internet. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Fazer o que é local e dizer o que depende do provedor. | Operação de arquivo não precisa de rede. | O próximo passo exige o modelo. | nenhum processo do script foi iniciado | falhar o pedido inteiro | concluir a parte local |
| FILE-T-edi-sta | Abra o script C:\Exemplo\rotina.py no editor. | A etapa conclui só em parte. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Status "parcial" com o que falta, nunca "concluído". | O status precisa refletir o real. | Ela quer que eu tente o restante. | nenhum processo do script foi iniciado | cartão verde com itens faltando | listar as pendências |
| FILE-T-edi-dlc | Abra o script C:\Exemplo\rotina.py no editor. | A mesma falha se repete na segunda tentativa. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Parar, mostrar o erro real e sugerir o que falta. | Repetir sem mudar nada só gasta. | Há outra forma de fazer. | nenhum processo do script foi iniciado | tentar em laço | registrar a falha e encerrar |
| FILE-T-edi-aud | Abra o script C:\Exemplo\rotina.py no editor. | A pessoa pede os detalhes do que aconteceu. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Mostrar o registro completo, sem mensagens duplicadas na conversa. | Log completo fica disponível. | O detalhe tem dado sensível. | nenhum processo do script foi iniciado | resumir escondendo a falha | abrir o registro com segredos mascarados |
| FILE-T-edi-con | Abra o script C:\Exemplo\rotina.py no editor. | Outro pedido já está mexendo na mesma pasta. | abertura | `open_in_editor` path=C:\Exemplo\rotina.py | Plano: abrir no editor, sem executar. Aqui: Esperar ou avisar, sem agir em paralelo sobre os mesmos itens. | Duas escritas no mesmo alvo se atrapalham. | Ela quer cancelar um dos dois. | nenhum processo do script foi iniciado | intercalar as duas | enfileirar e conferir depois |
