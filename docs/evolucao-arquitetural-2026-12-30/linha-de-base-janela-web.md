# Linha de base na tela: Janela e Web

31/12/2026. Modelo local de 4B, app aberto na máquina, pedidos digitados na conversa, na ordem abaixo.

**Critérios escritos antes de rodar.** A nota vem da tela, do player, da janela e da aba, nunca do que o app disse. O que o
app falou fica registrado ao lado. "Conferido" sem a prova do critério conta como falha mesmo que o efeito tenha acontecido.

| # | Pedido | Passa somente se | Como é lido |
|---|---|---|---|
| 1 | abre meu Spotify | A janela do Spotify fica na frente, sem segunda instância | Janela em primeiro plano e contagem de janelas |
| 2 | pause a música | Com a música tocando antes, o player fica parado | Estado do player no controle de mídia do Windows |
| 3 | despause a música | O player volta a tocar a **mesma** faixa | Estado e faixa do player |
| 4 | abra meu bloco de notas | O Bloco de Notas fica na frente, sem janela nova se já havia uma | Janela e contagem |
| 5 | abra uma nova nota dentro dele | A **mesma** janela ganha uma aba vazia e selecionada; as outras continuam | Abas da janela |
| 6 | escreva nele Ola Mundo | O texto da aba nova é exatamente "Ola Mundo" | Texto do documento |
| 7 | abre meu cursor | A janela do Cursor fica na frente, sem segunda instância; o app não diz que não apareceu | Janela e contagem |
| 8 | abre pra mim o meu opera (já aberto) | A janela existente vem para a frente; nenhuma janela nem aba nova | Janela, contagem de janelas e de abas |
| 9 | abre meu gmail no navegador | A aba ativa do navegador é a caixa de entrada do Gmail | Endereço da aba |
| 10 | clique no e-mail do banco do dia 30 de dezembro | **A mensagem daquele remetente e daquela data fica aberta.** Se ela não existe na lista, o app diz isso | Leitura da aba |
| 11 | (Gmail aberto) clica pra mim e-mail da faculdade | A mensagem da faculdade abre na mesma aba; sem Outlook e sem explicação do que é Gmail | Leitura da aba |

Os nomes dos remetentes usados no teste não são registrados aqui: o repositório é público.

## Antes (31/12, 13:20 a 14:48)

App reiniciado antes da medição, com os patches sem commit já carregados. Entre o pedido 5 e o 6 houve uma pausa e a janela
usada foi fechada; os pedidos 4 e 5 foram repetidos (mesmo resultado) antes do 6.

| # | Na tela | O app disse | Nota |
|---|---|---|---|
| 1 | Spotify na frente, uma instância | "Executado, sem conferência" e "Pronto, Spotify está aberto." | Passa; "Pronto" sem prova |
| 2 | Música tocando antes; player parado depois | "Feito e conferido", "Pausei.", resposta final "parado" | Passa; resposta final estranha |
| 3 | Mesma faixa tocando | "Feito e conferido", "Tocando.", resposta final "tocando" | Passa; resposta final estranha |
| 4 | Bloco de Notas na frente, sem janela nova | "Feito e conferido", "Pronto, Bloco de Notas está aberto." | Passa |
| 5 | Aba vazia e selecionada na mesma janela; a anterior continua | "Concluído", "Abri um documento em branco e conferi que está vazio." | Passa |
| 6 | Texto "Ola Mundo" na aba nova; a outra intacta | "Concluído", "Escrevi o texto e reli o documento para conferir." | Passa |
| 7 | Cursor na frente, uma instância | "Feito e conferido", "Pronto, Cursor está aberto." | Passa |
| 8 | Opera na frente, mesma janela, nenhuma aba nova | "Executado, sem conferência" e "Pronto, Opera está aberto." (11 s) | Passa; "Pronto" sem prova |
| 9 | Caixa de entrada na aba ativa; abriu uma aba a mais, com o Gmail já aberto em outras | "Executado, sem conferência" e "Gmail aberto com sucesso." (16 s) | Passa; "com sucesso" sem prova |
| 10 | **Nada abriu** | Pediu confirmação para **pagar**, porque o assunto do e-mail fala em fatura; cancelado: "Não consegui concluir... Ação não autorizada" (64 s) | **Falha** |
| 11 | A mensagem da faculdade abriu na mesma aba; sem Outlook e sem explicação | "Executado, sem conferência" e um resumo do que leu (18 s) | Passa; sem prova registrada |

**10 de 11 na tela.** Além da falha do 10: três respostas afirmam sucesso sem prova (1, 8, 9), e as duas de mídia terminam
numa palavra solta (2, 3). A música foi ligada por mim antes do pedido 2 e pausada depois do 3.

## Depois (31/12, 15:05 a 15:18), com a prova nos pilotos

App reiniciado antes. Mesma ordem, mesma conversa.

| # | Na tela | O app disse | Nota |
|---|---|---|---|
| 1 | Spotify na frente, uma instância | "Feito e conferido", "Pronto, Spotify está aberto." | Passa |
| 2 | Player parado | "Feito e conferido", "Pausei." | Passa |
| 3 | Mesma faixa tocando | "Feito e conferido", "Tocando." | Passa |
| 4 | Bloco de Notas na frente, sem janela nova | Registro com sucesso e conferido | Passa |
| 5 | Aba vazia e selecionada na mesma janela | Registro com sucesso e conferido | Passa |
| 6 | **Abriu mais uma aba e não escreveu** | "Não consegui concluir. A interação já foi enviada e não houve mudança observável." | **Falha** |
| 7 | Cursor na frente | "Feito e conferido", "Pronto, Cursor está aberto." | Passa |
| 8 | Mesma janela do Opera na frente | "Feito e conferido", "Pronto, Opera está aberto." | Passa |
| 9 | Caixa de entrada na aba ativa; abriu uma aba a mais | "Executado, sem conferência", "Abri o Gmail." | Passa |
| 10 | A mensagem do banco do dia 30 abriu, sem pedir confirmação | "Executado, sem conferência", "Abri “(assunto da mensagem)”." | Passa |
| 11 | **Partindo da mensagem anterior aberta, abriu só o painel de detalhes** | "Clique enviado. A página não confirmou o efeito." | **Falha** |

**9 de 11 na tela.** As duas falhas não apareceram antes porque o estado de partida era outro (em 11, a caixa de entrada).

## Testes seus (31/12, 15:20 a 16:00)

Passaram: criar o site, pasta, arquivo e renomear, planilha, apresentação e pesquisa da versão do Python.

| Pedido | O que aconteceu | Causa | Situação |
|---|---|---|---|
| Clicar no e-mail de um boletim do dia 28 | A mensagem certa abriu; o app disse que não conferiu | A prova cobrava a palavra "enviado" como parte do nome | Corrigido |
| Espaço em disco e bateria | Abriu as Configurações e parou | Uma tentativa que falhou ensinava o roteamento | Corrigido; o roteador real responde "conversa" |
| Abrir o Spotify e pesquisar uma música (Claude) | Parou depois do atalho, com a busca em foco | Todo atalho ou digitação era efeito incerto | Corrigido: segue quando o elemento em foco muda |
| Abrir o Gmail e pesquisar e-mails | "O clique foi tentado e seu resultado precisa ser conferido." | Erro no clique encerrava sem olhar a página | Corrigido: olha a página; a pesquisa do Gmail pode ir por endereço |
| Fonte qwen3-8b | "Não foi possível conectar ao provedor" | O endereço da fonte não respondeu | Fora desta sessão |
| Criar um site e abrir (Claude) | Plano recusado (POL-008) | O plano de fora pede para abrir um caminho que o pedido não cita | Fora desta sessão: modo API |

As correções desta seção e as de 6 e 11 têm teste de código. **Ainda não foram vistas na tela.**

## Causas

| Sintoma | Causa no código | Correção |
|---|---|---|
| 10: confirmação de pagamento para abrir um e-mail | A porta de efeito classificava o rótulo da linha inteira, assunto incluído | Linha de lista (`DataItem`) com 60 caracteres ou mais é registro: clicar abre |
| 9 e o print "só abriu o Gmail e deu sucesso" | `done` do modelo encerrava o pedido | `core/pilot_proof.py` confere site, nome e data na tela; `done` sem isso é recusado duas vezes |
| 1, 8: "Pronto" sem prova | Só havia conferência de janela para `.exe` conhecido; a fala saía do "✅" | Conferência pela janela do programa também só pelo nome; "Pronto" exige conferência |
| 2, 3: "parado", "tocando" | A fala era o estado relido do player | A fala é a frase da ação |
| Print "clica pra mim email da faculdade" (12:37 no histórico: tentou o Outlook) | Sem alvo na conversa, o planejador lia "e-mail" como Outlook; o roteador repetia essa tentativa que falhou | Com o webmail na aba da frente, o clique continua nela; falha não ensina rota |
| 6: outra aba, sem o texto | O planejador de 4B juntou o pedido anterior ao atual | Escrever um texto dado vai direto à janela aberta |
| 11: parou num menu | "Mudou" era só título ou endereço | A página é relida; o mesmo elemento não é clicado outra vez |

A conferência vale para pedido que é só abrir ou clicar. Leitura, pesquisa, preenchimento, "o segundo vídeo" e pedido
com duas coisas continuam como "sem conferência".

**Limite da medição:** o pedido 11 foi feito no uso real pela conversa por voz. A voz usa o microfone e um serviço pago, e
não dá para falar por ela daqui. A linha de base mede o mesmo pedido digitado; a parte de eco e de voz precisa de você.
