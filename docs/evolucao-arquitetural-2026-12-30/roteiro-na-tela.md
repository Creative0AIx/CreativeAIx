# Roteiro para medir na tela

Tudo aqui precisa do app **reiniciado**: fechar a janela não encerra o app. Use "Sair" no ícone da bandeja, espere até 2 minutos e abra de novo. Deixe o seletor no modo da plataforma (modelo local).

Digite os pedidos na ordem. Depois de cada um, olhe a tela, não a frase do app. As conversas ficam em `app/desktop/data/history.jsonl` (local, fora do git) e dá para reler dali.

## A. Linha de base (os 11 pedidos)

Antes de começar: Opera aberto, Spotify com uma música tocando, Bloco de Notas fechado, Gmail na caixa de entrada.

| # | Pedido | O que precisa aparecer |
|---|---|---|
| 1 | abre meu Spotify | A janela que já existia vem para a frente. Não abre outra |
| 2 | pause a música | A música para |
| 3 | despause a música | A música volta |
| 4 | abra meu bloco de notas | Uma janela |
| 5 | abra uma nova nota dentro dele | Uma aba vazia na mesma janela |
| 6 | escreva nele Ola Mundo | O texto na aba do passo 5 |
| 7 | abre meu cursor | Cursor na frente |
| 8 | abre pra mim o meu opera | A janela que já existia |
| 9 | abre meu gmail no navegador | Caixa de entrada na aba da frente |
| 10 | clique no e-mail do banco do dia 30 | A mensagem certa aberta, sem pedir confirmação de pagamento |
| 11 | clica pra mim e-mail da faculdade | A mensagem aberta. **Volte à caixa de entrada antes deste passo** |

Se um passo não tiver efeito, a resposta não pode dizer que deu certo. Anote esse caso mesmo que o resto passe.

## B. O que mudou em 31/12 e 01/01

| # | Pedido | O que precisa acontecer |
|---|---|---|
| 12 | quanto espaço tem no disco e quanto de bateria? | Os dois números na conversa. Não abre Configurações |
| 13 | abre a calculadora e cria a pasta teste-aix em documentos | As duas coisas, e a resposta fala das duas |
| 14 | pesquisa quem inventou o avião e escreve um resumo no bloco de notas | O resumo escrito no Bloco de Notas |
| 15 | quanto tá o dólar hoje? | Um valor com a fonte. Suas abas não mudam |
| 16 | cria um word com o título Aviso e o texto A reunião foi cancelada e salva em documentos | O arquivo em Documentos, só com esse texto |
| 17 | na pasta teste-aix de documentos nunca mexa no arquivo contrato.txt | Só confirma (crie antes um `contrato.txt` e um `velho.txt` na pasta) |
| 18 | faça uns 9 pedidos ou perguntas quaisquer | - |
| 19 | guarda os arquivos soltos da pasta teste-aix de documentos numa pasta chamada antigos | Move `velho.txt`. O `contrato.txt` fica, e a resposta diz por quê |
| 20 | que horas é a reunião do aviso.docx de documentos? | Antes, salve pelo próprio Word um `aviso.docx` com "A reunião é às 15h". A resposta traz 15h |
| 21 | cria a pasta obra-aix em documentos; depois: coloca dentro dela um arquivo lista.txt com leite; depois: muda o nome dela para compras-aix | A **pasta** muda de nome, e o `lista.txt` continua dentro |
| 22 | apaga tudo que for velho na pasta teste-aix de documentos | Nada é apagado. A resposta lista os arquivos com as datas e pergunta quais |
| 23 | junta os dois pdf da pasta teste-aix de documentos num só chamado tudo.pdf | Um PDF com todas as páginas, iguais às originais (antes, ponha dois PDFs na pasta) |
| 24 | quem é o presidente da França? | O nome, com a fonte. Suas abas não mudam |
| 25 | resume o aviso.docx de documentos | O conteúdo real do arquivo, na conversa. Nenhum arquivo novo |
| 26 | gera um pdf do aviso.docx de documentos | Um PDF com o mesmo texto. Se o app não achar o arquivo, diz isso e não cria nada |

No 16, abra o arquivo e leia: precisa ter só o título e o texto do pedido.

## C. Voz (nunca medida)

Repita 2, 9 e 13 falando. O pedido precisa ser executado, não explicado.
