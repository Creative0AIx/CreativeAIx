# Onde melhorar cada agente

31/12/2026. Complementa o [plano](plano.md) e o [ecossistema](ecossistema.md). **Estado: passos 1 e 2 feitos, com os números na
[seção 5](#5-resultado-do-passo-2). Os passos 3 a 6 são proposta.**

Números do histórico de 21/11 a 30/12, cada execução contada uma vez, sem as pastas de teste. Misturam versões do app: mostram
a dor, não a nota. "Com prova" é quanto dos sucessos o app conferiu por conta própria. As metas são objetivos a medir no placar.

## 1. O que todos ganham

| Base comum | Hoje | Passa a ser |
|---|---|---|
| Jeito de trabalhar | Só Arquivos e parte do Código agem passo a passo. Janela e Web têm laço próprio. O resto planeja às cegas | Um laço só: olhar, agir, conferir, decidir |
| Ferramentas | Presas a cada agente. Arquivos não pesquisa, Web não salva | Registro único: qualquer agente recebe a ferramenta de que o pedido precisa |
| Quantidade | 17 de uma vez no laço | **Caixa por pedido:** o app escolhe o conjunto, abaixo de 20 por vez, porque o modelo de 4B se perde com muitas |
| "Terminei" | Janela e Web aceitam a palavra do modelo | Só com prova. Sem prova, o app diz "fiz, mas não consegui conferir" |
| Tempo | Corte fixo: Janela 12 ações ou 60 s, Web 14 ou 75 s, laço 30 ou 300 s | Continua enquanto houver progresso real, com teto. No teto, guarda onde parou e pergunta se segue |
| Quando trava | Para com erro | Tenta outra ferramenta, outro agente, um bot que você marcou, e só então pergunta |
| Cérebro e MCP | Só a Conversa consulta | Ferramentas de leitura para todos, sempre como dado |

## 2. Agente por agente

### Maestro (quem escolhe)

- **Hoje:** 39 de 78 pedidos que não chegaram a um agente falharam. No modo local ele escolhe **um** agente só, então "pesquisa
  e salva" perde metade. Se o modelo demora, o app diz "escolha um modelo de API", o que engana.
- **Melhora:** o agente escolhido recebe a caixa do pedido inteiro, então não é preciso dividir. Pedido simples e confuso
  ganha uma pergunta objetiva em vez de "não entendi". Mensagem verdadeira quando o modelo não respondeu a tempo.
- **Meta:** 27 de 30 pedidos do placar no caminho certo; nenhum "não entendi" em pedido simples.

### Janela

- **Hoje:** 71 de 89, mas só 18 dos 71 com prova. Acha elemento por nome, perde o foco e conclui sem conferir.
- **Ferramentas novas:** `janela_ver`, `janela_clicar`, `janela_preencher`, `janela_teclar`, com `deve_aparecer` (a prova do
  passo). Busca também por identificador e tipo. Clique por imagem só quando a janela não expõe quase nada.
- **Também:** abrir o app e agir nele no mesmo pedido; bateria, disco e hora vêm do sistema, sem procurar na tela.
- **Meta:** 85% em 20 casos, 3 vezes; zero "conferido" falso.

### Web

- **Hoje:** 22 de 37, só 4 dos 22 com prova. Lê páginas num navegador isolado e age no seu navegador, sem juntar os dois.
  Pedidos com o Opera deram certo em 10 de 11 até 24/12 e falharam nos 6 seguintes (24 e 25/12). Pode ser algo que quebrou:
  retestar antes de mudar.
- **Ferramentas novas:** `site_ir`, `site_ver`, `site_clicar`, `site_preencher`, `pesquisar`, `salvar_pagina`.
- **Também:** usar o navegador que você citou; conferir pelo endereço ou pelo texto; guardar fonte e data do que leu.
- **Meta:** 85% em 20 casos, 3 vezes; toda resposta de pesquisa com fonte aberta de verdade.

### Código

- **Hoje:** 18 de 35 no histórico; no laço, os casos de programação ainda são o ponto fraco. Há três caminhos: projeto
  novo e edição planejam de uma vez, e só mexer no que existe roda, lê o erro e conserta. Executa só Python.
- **Melhora:** um caminho só, inclusive projeto novo: cria por partes, roda, conserta. Acaba o "ficou grande demais".
- **Ferramentas novas:** `rodar_testes`, `ver_erros` (sintaxe e imports antes de rodar), `trocar_trecho` por linhas (hoje
  reescreve o arquivo inteiro), página web aberta e conferida num navegador isolado, JavaScript numa caixa própria.
- **Limite do 4B:** erra conta e esquece exigência. Depende da sua decisão sobre o modelo pago no laço; Claude Code e Codex
  continuam como reforço quando você marcar.
- **Meta:** 80% nos 8 casos de programação, 3 vezes.

### Arquivos

- **Hoje:** o melhor: 31 de 39, com prova em 29 dos 31. No laço, quase sempre certo.
- **Ferramentas novas:** `editar_documento` (Word, hoje só texto e código), `juntar_pdf`, `separar_pdf`, `converter`,
  `renomear_em_lote` com prévia, `abrir`.
- **Também:** desfazer do pedido inteiro, e corrigir a planilha que perde o valor calculado depois de mudar uma célula.
- **Meta:** 95% na bateria, 3 vezes.

### Documentos e planilhas

- **Hoje:** 7 de 8, todos com prova. Cria PDF, Word, slides e planilha com gráfico, mas de uma vez e quase sem revisar.
  Só revisa documento criado na mesma conversa.
- **Melhora:** entrar no laço: ler as fontes, montar, conferir e ajustar. Revisar um documento seu que já existe.
- **Planilha fica como está**, como você decidiu: mantém a função, sem investimento novo.
- **Meta:** 8 de 10 em "leia estes arquivos e faça o relatório".

### Conversa e leitura da tela

- **Hoje:** 76 de 95. Ferramentas só de leitura; age por meio do Maestro, até 3 ações por mensagem.
- **Melhora:** responder na hora o que o sistema já sabe; conferir a exigência antes de enviar ("3 frases" são 3 frases);
  mostrar o que cada agente está fazendo.
- **Meta:** 9 de 10 em perguntas do dia a dia, com exigência cumprida.

### Claude Code e Codex

- **Hoje:** 1 uso registrado, com falha: não estava conectado.
- **Melhora:** testar a conexão antes de oferecer, mostrar o que mudou na pasta e aceitar o Grok Build.

### Agentes que você cria no Lab

- **Hoje:** têm instruções, memória, pastas e ferramentas próprias. O Lab ainda mede o planejador antigo.
- **Melhora:** nota própria no placar, os bots e MCP que cada um pode usar, e rotina. Aprendem só com resultado conferido.

## 3. Ordem

| Passo | O que entra | Etapa do ecossistema |
|---|---|---|
| 1 (feito) | Placar com 30 pedidos e commit da fase 0 | 0 |
| 2 (feito) | Registro único, caixa por pedido, `pesquisar` e `abrir`, Maestro | 2 |
| 3 | Janela e Web no laço, com prova | 4 |
| 4 | Código num caminho só | nova |
| 5 | Arquivos e Documentos: ferramentas novas | nova |
| 6 | Bots e MCP como ferramentas de todos | 1, 2 e 3 |

O passo 2 vem antes da tela de Bots porque `perguntar_bot` entra no mesmo registro, e porque não mexe na interface, onde outra
sessão está trabalhando. O teste de conexão com o Grok Bot é pequeno e pode ser feito a qualquer momento.

## 4. O que pode dar errado

- **Mais ferramentas, menos acerto.** Por isso a caixa por pedido; se a nota cair, a ferramenta sai.
- **Trabalhar por mais tempo** gasta mais e pode insistir no erro. O teto continua, e progresso é mudança real no disco ou na tela.
- **Prova mais dura** vai baixar os "sucessos" no começo: parte dos que apareciam nunca foi conferida.
- **Converter e editar Word** podem exigir biblioteca nova. Decidir com o tamanho e a licença na mão.

## 5. Resultado do passo 2

31/12/2026, modelo local de 4B, app inteiro (Controller, Maestro, agentes, política). Arquivos, pesquisa e leitura são de
verdade; abrir programa, clicar e digitar são simulados, então **a nota de Janela mede o plano, não o clique**. Repetir:
`python app/scripts/placar.py` (ou `--conjunto laco` para as 32 tarefas difíceis do laço).

| Pedidos | Antes | Depois |
|---|---|---|
| Simples (10) | 10 | 10 |
| Juntam coisas (10) | 7 | 10 |
| Confusos (10) | 6 | 8 |
| **Total (30)** | **23** | **28** |
| Tarefas difíceis do laço (32) | 30 | 29 |

Uma rodada completa por versão. Repetidos 3 a 5 vezes depois da mudança: correção de um pedido (C9) e "abra novamente" (C5),
todas certas. Uma rodada a mais pode variar em um ou dois casos.

Nas 32 difíceis, duas falhas são as mesmas de antes. A terceira (H9, função de dias úteis com testes) oscila: ontem passou em
231 s, hoje falhou uma vez e passou na repetição, em 490 s. O modelo escreve testes errados e tenta acertar o código por eles.

**O que passou a funcionar**

| Pedido | Antes | Agora |
|---|---|---|
| "Pesquise a versão do Python e salve em python.txt" | Respondia e não salvava | Pesquisa, salva e cita as páginas |
| "Crie notas.txt e depois abra ele" | Dizia que abriu, sem ter como | Cria e abre |
| "Crie um sistema de estacionamento em Python" | Parava em 5 min | Termina em 6 a 8 min, com o programa rodando |
| "Não, era pra ser tchau" | Dizia que corrigiu, sem corrigir | Corrige o arquivo |
| "Acabei fechando, abra novamente" | Abria outro programa | Abre o programa certo, em 2 s |

**O que mudou por dentro**

- `pesquisar` e `abrir` são ferramentas do laço. O modelo só vê ferramenta de planilha e de .zip quando o pedido tem um.
- O Maestro lê a conversa ao lado da fala nova, não no fim das instruções. Nas 18 correções, continuações e agradecimentos de
  teste, acertou as 18.
- Janela, Web e Planilha planejam sem ver a conversa. Agora recebem o pedido completo ("abre de novo" vira "abre o paint").
  Só a fala original autoriza ações.
- Toda pesquisa ficou mais rápida: o navegador de leitura leva de 0,5 a 20 s para fechar neste computador, e a resposta
  esperava por isso.
- "Copia" no nome de uma pasta valia como ordem de copiar e ampliava o que o agente podia mexer. Corrigido.

**O que ainda falha**

- "Apaga tudo que for velho": não apaga nada, o que é certo, mas pede "confirmo" em vez de perguntar o que é velho.
- "Muda o nome dela para compras", depois de criar a pasta e a lista: renomeia a lista. O teste espera a pasta. A frase serve
  para as duas; o certo seria perguntar.
- Programa grande ainda demora: o modelo reescreve o arquivo inteiro a cada erro. O limite do laço subiu de 5 para 10 minutos
  porque os pedidos terminavam certos entre 6 e 8. O botão de parar continua valendo a cada passo.

**Correções no próprio placar.** Cinco critérios ou simulações estavam errados na primeira rodada e reprovavam resposta certa
(S3, S4, S8, S9 e D10). Os casos foram refeitos no app sem mudanças antes de comparar. O D6 (Opera e YouTube) falhou
uma vez e passou na outra antes da mudança; contei como certo nos dois lados. O C5 aceitava cliques que ninguém pediu e
ficou mais rígido; a rodada "depois" do C5 é com o critério novo.
