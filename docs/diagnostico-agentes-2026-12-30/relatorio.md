# Por que os agentes erravam o básico, e o que mudou

30/12/2026. Ramo `desenvolvimento`, sobre `aceaa4b`. Modelo local `qwen3.5:4b-q4_K_M`, custo US$ 0.
As mudanças estão no código, **sem commit**.

## Resumo

- **A causa principal não era o modelo.** O app obrigava o modelo a escrever o plano inteiro de uma vez, sem ver nada,
  e só depois executava. Se o primeiro passo saía diferente do previsto, não havia como corrigir.
- Os agentes de Arquivos e de Código agora trabalham **um passo de cada vez**: fazem, veem o resultado e decidem o
  próximo. É assim que funcionam o OpenClaw, o Claude Code e parecidos.
- Com o **mesmo modelo de 4B**, a bateria difícil foi de **2 em 17** para **15 em 17**.
- Em 12 pedidos novos, escritos antes de rodar qualquer um deles, foram **9 em 12** na primeira vez e **10 em 12** no código
  final.
- **Arquivos, memória e várias etapas: quase sempre certo.** Programação: dos 8 casos, 5 acertam sempre e 3 erram na
  maioria das vezes.
- Na janela do app, renomear uma pasta duas vezes, em duas mensagens, funcionou: 36 s na primeira (com a carga do modelo)
  e 8 s na segunda.
- **Um modelo mais forte ajuda, mas só depois disso.** O que sobra de erro é de programação: conta errada, exigência
  esquecida e lentidão.

## O que causava cada dor

| O que você via | Causa | O que mudou |
|---|---|---|
| Não renomeava uma pasta duas vezes | O nome novo fica **ao lado** da pasta citada, e a regra de segurança só deixava mexer **dentro** dela. Era impossível | Renomear e copiar a própria pasta citada, com um nome livre ao lado, faz parte do pedido |
| "Move X para a pasta Y" recusado | Com dois caminhos escritos, só o primeiro contava, e a pasta citada não podia sair do lugar | Todos os caminhos escritos contam. 12 formas comuns de pedir viraram teste fixo |
| "Apaga o arquivo X, confirmo" recusado | O próprio arquivo citado era tratado como a raiz do pedido | Um arquivo citado pode ser apagado, com o "confirmo" e o clique na tela, como antes |
| Não lembrava: "agora renomeia ela" | O agente recebia só a frase solta | Recebe a conversa, com o que foi feito de verdade em cada pedido (caminhos exatos) |
| "Volta o nome dela para Fotos" abria a busca do Windows | Quem escolhe o agente também só via a frase solta | A escolha vê os 3 últimos pedidos: de 16 para 19 certos em 20 frases |
| Mudar de assunto na mesma conversa confundia o agente | O pedido novo, com o caminho completo escrito, era misturado com a pasta anterior. Visto na janela do app | Quem escreve o caminho completo já disse tudo: o pedido segue como a pessoa escreveu |
| Uma pasta chamada "Fotos" ou "docs" atrapalhava | O nome dentro do caminho era lido como o app Fotos ou o Google Docs | Nome dentro de um caminho é pasta, não app |
| "Abre o arquivo X, acha o erro e corrige" só tentava abrir | Um atalho via "abre" e usava a frase inteira como nome do arquivo | O atalho só vale quando não há outro pedido depois do caminho |
| Foto renomeada parava de abrir | "Renomeia para viagem_1" tirava o `.jpg` | A extensão fica, a não ser que a pessoa fale dela |
| "O que você alterou?" sem resposta | Nada guardava a lista do que foi feito | A lista fica na conversa |
| Programa entregue com erro | O agente nunca podia rodar o que escrevia | Roda numa cópia isolada, lê o erro e conserta |
| Dizia "feito" sem ter feito | O texto do modelo valia como resultado | O app relê o disco no fim. Se nada mudou, a resposta diz isso |
| Esquecia uma das exigências | Ninguém relia o pedido | Antes de encerrar um código, o agente confere item por item |
| Regra nova para cada frase | Dezenas de expressões tentavam adivinhar o que o modelo deveria ter olhado | Parte delas saiu: agora ele olha |

## Medição

O critério de cada caso foi escrito antes de rodar. A nota vem do arquivo no disco ou do programa executado, nunca do
que o app disse. Uma pessoa simulada responde "sim" às confirmações.

| Motor (mesmo modelo de 4B) | Certos | Disse que fez, sem ter feito | Tempo mediano |
|---|---|---|---|
| App antes | 2 de 17 | 6 | 16,8 s |
| Laço experimental, sem raciocínio | 14 de 17 | 3 | 10,9 s |
| Laço experimental, com raciocínio | 16 de 17 | 1 | 16,9 s |
| **App agora, 17 originais, 1ª rodada** | **15 de 17** | 1 | 22,0 s |
| **App agora, 17 originais, código final** | **15 de 17** | 1 | 22,0 s |
| **App agora, 12 inéditos, 1ª rodada** | **9 de 12** | 2 | 31,0 s |
| **App agora, 12 inéditos, código final** | **10 de 12** | 1 | 38,6 s |
| App agora, 3 conversas que mudam de assunto, código final | 2 de 3 | 1 | 25,5 s |

O que ainda falha, juntando todas as rodadas do app novo:

| Caso | Acertos | O que acontece |
|---|---|---|
| Limpar contatos e pôr em ordem alfabética | 2 de 8 | Separa maiúsculas de minúsculas e diz que está certo |
| Criar um módulo de datas com teste | 1 de 4 | Erra a conta dentro do próprio teste e para nos 5 minutos. Avisa que não terminou |
| Acrescentar duas funções num programa | 4 de 12 | Esquece a exigência de o id nunca se repetir, ou se enrola no próprio teste |
| Contar erros por hora | 3 de 7 | Agrupa por minuto e diz que está certo |
| Trocar "Joao" por "Maria" numa carta | 3 de 10 | Troca certo, mas também ajusta "Prezado" para "Prezada" sem avisar |

Duas correções pequenas (nome de app dentro do caminho e extensão das fotos) entraram durante essa última medição. Dos 17
originais, só a fala de um caso mudava com elas, e ele foi repetido depois: 2 de 2.

No código final, uma das 2 falhas dos inéditos foi um pedido de leitura que ficou sem resposta do modelo enquanto a suíte
de testes ocupava o computador. Repetido sem essa carga, passou 4 de 4.

Os casos da tabela foram repetidos mais vezes justamente porque falhavam. Não dá para tirar daí uma taxa geral.

Sem o modelo, testei também 19 formas comuns de pedir (mover, copiar, renomear, criar, compactar, apagar), com a chamada
certa já pronta. O app recusava 7. Agora aceita 17. As 2 que restam são travas de exclusão, de propósito.

São poucas tentativas por caso: mostram a mudança de comportamento, não uma taxa exata. As correções depois da 1ª
rodada foram gerais, mas nasceram dela, então as rodadas seguintes dos inéditos já não são cegas. O número mais honesto
dos inéditos é o 9 em 12.

## Precisa de um modelo mais forte?

**Para arquivos e tarefas do dia a dia, não.** O de 4B resolve.

**Para programação, sim, ajuda.** O que ainda falha é do modelo:

- erra contas simples ao escrever o próprio teste e gasta minutos tentando consertar;
- reescreve o arquivo inteiro para mudar uma linha, a cerca de 46 tokens por segundo;
- às vezes entende uma exigência pela metade ("ordem alfabética" separando maiúsculas de minúsculas).

| Opção | Prós | Contras |
|---|---|---|
| Ficar no 4B | De graça, já instalado | Limite em programação |
| 9B local | De graça, melhor em ferramentas nos testes publicados | A versão boa (Q4, cerca de 6,6 GB) não cabe na placa de 6 GB; a que cabe (Q3, cerca de 4,3 GB) perde qualidade. Não testei |
| API barata (Haiku) no mesmo laço | Deve ser o maior salto em programação | Pago, e o custo no laço ainda não foi medido |

**Hoje o modo API não usa o laço.** Ele ainda pede o plano inteiro de uma vez, então marcar um modelo caro no seletor não
traz esse ganho. É o próximo passo mais importante.

## Programas rodando no computador: o que protege

| Proteção | Quem garante |
|---|---|
| Roda numa cópia da pasta. Só voltam arquivos novos ou mudados, nunca exclusões, e tudo pode ser desfeito | O app |
| Não grava fora da cópia | O Windows |
| Limite de tempo, memória e processos | O Windows |
| Sem internet, sem abrir outros programas, sem ler fora da cópia | **Só o Python.** Um programa feito para burlar conseguiria |
| Pergunta uma vez por pasta e conversa (`execution.agent_code`: `ask`, `on` ou `off`) | O app |

Arquivos de senha e chave não entram na cópia. Pastas do Windows e de credenciais são recusadas, mesmo se citadas.

## O que ainda não funciona

- **Pedido que junta agentes**: "pesquisa e salva", "cria e abre". No modo local, um pedido ainda vai para um agente só.
- **Desktop e Web** continuam com o piloto antigo. No histórico, Web acertou 24 de 53 e Desktop 86 de 117.
- **Apagar** exige a palavra "confirmo" no pedido e mais um clique, e uma pasta citada inteira não é apagada. São travas de
  segurança antigas: mantive, a mudança é decisão de quem usa.
- **Diz que está certo quando não está**: ainda acontece nos casos da tabela acima. O app garante que o arquivo foi mudado,
  mas não consegue garantir que o conteúdo cumpre o pedido.
- **Computador muito ocupado**: se o modelo local demora a escolher o agente, o app responde "escolha um modelo de API", o
  que engana. Devia dizer que o modelo não respondeu a tempo.
- Mudar uma célula apaga o valor calculado das fórmulas até a planilha ser aberta no Excel.
- A memória de pedidos ainda guarda 4 "deu certo" falsos do dia 30/12.
- O Lab mede o planejador antigo, não o laço.

## Plano

1. **Laço no modo API**, com teto de gasto por pedido. Repetir as duas baterias com um modelo barato e comparar acerto,
   tempo e custo. Pronto quando houver o custo por tarefa medido.
2. **Pesquisar e abrir dentro do laço.** Fecha "pesquisa e salva" e "cria e abre". Exige uma trava: depois de ler um
   arquivo da pessoa, nada do que foi lido pode ir numa busca.
3. **O mesmo laço no Desktop e no Web**: olhar a tela, agir, olhar de novo.
4. **Bloqueio de rede e de leitura pelo Windows** (AppContainer) nos programas, no lugar do bloqueio pelo Python.
5. **Lab medindo o laço**, com estas duas baterias (`bateria.py`, nesta pasta), 3 vezes por caso, a cada versão.
6. **Testar o 9B (Q3)**, se quiser ficar só no local.

## Onde está

- `app/core/work_loop.py`: o laço e as ferramentas. Usa os executores, o escopo, a conferência e o desfazer que já existiam.
- `app/core/code_sandbox.py` e `app/core/sandbox_guard.py`: a cópia isolada.
- `app/tests/test_work_loop.py`: os testes novos.
- `bateria.py`, nesta pasta: os 32 casos e o corretor.
- `docs/security-review.md`: a mudança de segurança.

## Verificação do código

- Suíte completa sobre o código final, em 4 partes: 2.331 testes, nenhuma falha. Depois dela só entrou a regra da extensão. A rodada
  seguinte, com 2.332 testes, teve 7 falhas em 3 arquivos, enquanto outra sessão editava os perfis dos agentes nesta mesma
  pasta. Os 3 arquivos passaram inteiros quando repetidos em seguida.
- São 44 testes novos em `test_work_loop.py`.
- Regressão com 10 pedidos da semana, com o modelo real: 8 de 10. As 2 falhas foram as fotos sem extensão (corrigida
  depois: 3 de 3 na repetição) e a carta da tabela acima.
- Teste rápido do agente de Código: 24 de 24. Inventário dos agentes em dia, código compila.
- Na janela do app: os dois renomeios certos. O terceiro pedido falhou e revelou a mistura de assuntos. A correção passou
  na mesma conversa pelo motor do app, mas **não foi repetida na janela**, que precisa ser reaberta para carregá-la.
