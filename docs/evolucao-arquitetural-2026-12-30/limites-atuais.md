# Limites atuais do CreativeAIx

| Campo | Valor |
|---|---|
| Data | 01/01/2027 (depois da evolução dos agentes; as versões de 31/12 estão superadas) |
| Destinatário | Qualquer agente que for revisar, medir ou alterar o app |
| Branch | `desenvolvimento`, sobre o commit `bc19990` |
| Estado do git | Nada desta linha commitado. Sem push e sem PR |
| Modelo das medições recentes | Local, 4B (`qwen3.5:4b-q4_K_M` no Ollama), via `chat.platform_model` |
| Repositório | Público |

Este arquivo descreve o que o app **é hoje**, o que **ainda falha**, e o que um agente **não deve assumir**. Não é ordem de implementação. A ordem de correção da prova nos pilotos está em [`prompt-correcao-prova-pilotos.md`](prompt-correcao-prova-pilotos.md).

Confira o código e o `git status` antes de agir. Relatório, CHANGELOG e este arquivo podem atrasar em relação ao diretório de trabalho.

---

## 1. Como ler o estado

Três fontes, nesta ordem:

1. **A tela, a janela, o player e a aba.** A frase do app não prova o efeito.
2. **O código em execução.** O processo precisa ter sido reiniciado depois da última alteração. Código no disco e app aberto podem divergir.
3. **Teste automatizado.** Prova a lógica com dublê. Não prova o comportamento na tela.

Não use como nota:

- o histórico antigo misturado (várias versões do app);
- o placar (`app/scripts/placar.py`) sozinho: cliques de janela e navegador ali são simulados;
- “Feito e conferido”, “Pronto” ou “com sucesso” na resposta;
- o `done` do modelo nos pilotos de Janela e Web.

IDs de pedido (hora e sufixo) ficam em `app/desktop/data/history.jsonl`, local e fora do git. Não copie remetente, assunto ou endereço de e-mail para o repositório.

---

## 2. O que o app já faz de forma sólida

O desenho que funciona: conversa e Maestro na frente; Arquivos e Código no laço (`work_loop.py`) que age, relê o disco e decide; políticas e risco em código, fora do modelo; selo separado da frase.

| Área | Situação em 31/12 | Evidência |
|---|---|---|
| Arquivos | O caminho mais confiável. Relê o disco | Inventário: FILE 21 ferramentas, 14 com verificador independente |
| Código no laço | Age e confere artefato; programação ainda é o ponto fraco | Inventário: CODE 7 ferramentas, 6 com verificador |
| Dados / documentos | Cria planilha, slides, pasta, arquivo; revisão ainda rasa | Uso real em 31/12 passou nesses pedidos; não reconferidos um a um nesta nota |
| Abrir Spotify, Cursor, Opera, Bloco de Notas já abertos | Reusa a janela pelo processo; não abre segunda instância nos casos medidos | Linha de base, linhas 1, 4, 7, 8 |
| Pausar e despausar | Sessão de mídia do Windows, não tecla de alternância | Linha de base, linhas 2 e 3 |
| Nova nota no Bloco de Notas | Aba vazia na mesma janela | Linha de base, linha 5 (`151141-e3d5`) |
| Abrir Gmail | Caixa de entrada na aba ativa | Linha de base, linha 9 |
| Clique no e-mail do banco do dia 30 | Na medição “depois”, a mensagem abriu e não pediu confirmação de pagamento | Linha de base, linha 10 (`151615-34e5`) |
| Fases 0, 1 (menos o item 3) e 2 do plano | Laço de arquivos endurecido; registro único; pedidos que juntam tarefas | [`plano.md`](plano.md) |

Inventário gerado (`docs/architecture/agent-inventory.md`):

| Agente | Ferramentas | Com verificador independente |
|---|---:|---:|
| FILE | 21 | 14 |
| CODE | 7 | 6 |
| DATA | 3 | 2 |
| DESKTOP | 24 | 1 (`media`) |
| WEB | 13 | 0 |

Janela e Web ainda não têm o mesmo contrato de prova que Arquivos.

---

## 3. Limites de arquitetura

Há **dois jeitos de trabalhar**, e isso é o limite central.

```
pedido
  ├ Arquivos / Código → work_loop: ferramenta do registro, age, relê, decide
  ├ Janela → app_pilot.py: JSON do modelo, clique, "done"
  ├ Web    → browser_pilot.py: JSON do modelo, clique, "done"
  ├ Dados  → plano de uma vez
  └ API    → plano inteiro de uma vez (não executa no laço; decisão de custo)
```

Consequências:

- O 4B local se perde com muitas ferramentas e com pedido composto. A caixa por pedido existe para isso; Janela e Web ainda não migraram para o registro.
- Janela acha elemento sobretudo por **nome**. Busca por automation id e tipo é Fase 3, ainda não feita.
- Web lê página e age no navegador da pessoa; os dois caminhos não estão unificados.
- Continuação (“nele”, “nessa aba”) depende do alvo da sessão e do processo da janela. Título sozinho não basta; ainda há furos.
- No modo local, um pedido para agentes diferentes vira etapas (`local_helper.route`): o modelo separa e o código confere que as etapas são a fala da pessoa, inteira e na ordem. Na bateria de rotas, 8 de 8 pedidos compostos (antes 0 de 8). Custa uma chamada a mais, cerca de 1,7 s.
- Uma etapa **incerta** segura só as que dependem dela. Quem decide a dependência é o modelo local (13 de 14 na medição; o erro foi segurar uma que podia seguir). Etapa cancelada, sem tempo ou à espera de confirmação ainda para todas.
- "Tem como você…?" e "dá pra…?" ainda são lidos como ordem (2 de 10 perguntas da bateria).
- Pergunta com "?" sobre fato público que muda com o tempo vai para a leitura isolada na web. O modelo local separa fixo, mundo e pessoal (29 de 30). Sem "?", ou com a fonte em API ou MCP, a regra não age. Sem internet, a resposta é uma falha, não a memória do modelo.
- Modo API (Claude etc.) planeja e não entra no mesmo laço. Fonte `qwen3-8b` falhou em 31/12 com “Não foi possível conectar ao provedor”. Medição misturando 4B e Claude **não vale** como nota do 4B.
- MCP é leitura, e só na conversa. Escrita MCP está fora.
- Agente falando com agente no meio da tarefa está fora.
- Isolamento de código ainda é Python (`code_sandbox.py`), não AppContainer.
- O que a pessoa mandou preservar antes na conversa ("nunca mexa no contrato.txt") é cobrado pelo executor (`automation.kept`), só no modelo local. Ele olha as últimas 200 falas; uma ordem mais antiga que isso se perde. No modo API a fala vai na conversa, sem trava em código. Apagar continua pedindo confirmação na tela.
- Texto ditado (`core/dictated.py`) é conferido contra as palavras da pessoa, no modo local. Se o modelo não reconhecer que houve ditado, nada é cobrado: a proteção falha em silêncio, sem afirmar nada a mais. Modo API não tem essa conferência.
- Programas: a saída de um teste é relida fora da conversa que o escreveu, e teste velho roda de novo se o código mudou. Um teste que **não cobre** a exigência ainda passa: o app vê que o teste passou, não que ele era suficiente, e a resposta avisa isso. Duas saídas foram medidas e descartadas: um revisor com contexto limpo (5 de 10) e um teste escrito só a partir do pedido (acusou 6 de 10 programas certos, e num caso o modelo estragou um programa certo para agradar o teste).
- Contagens em tabela: a resposta avisa quando um grupo passa do número de linhas de um `.csv` (soma no lugar de contagem) e quando nenhuma linha foi agrupada. É aviso, não veredito: contar por minuto em vez de por hora ainda pode sair.
- Documento como fonte ("resume o X.docx"): no modo local, o laço lê e escreve. Para apresentação e planilha, e no modo API, o texto da fonte vai junto no pedido (até 9.000 caracteres, somando as fontes); o que passar disso fica de fora. Nome de arquivo com espaço e sem caminho completo não é reconhecido como fonte.
- Mover "tudo, menos X": o modelo vê uma vez o que continua na pasta (até 20 nomes). Subpastas não entram na lista.
- Projeto inteiro pode parar no limite de passos.
- Áudio e vídeo: não há como gerar. O app avisa o modelo antes e recusa o resultado que não for do formato.
- Juntar PDFs (`core/pdf_join.py`, com o Qt que já vem no app): cada página entra como imagem a 200 dpi, com o texto por baixo. Links, formulários, assinaturas e a nitidez do texto ampliado se perdem, e o arquivo fica maior. Limite de 200 páginas e 64 MB. Sem perda, só com uma biblioteca nova (`pypdf`).
- `local_helper.enabled` está `false` no `config.yaml`. Continuação local ainda pode ocorrer por outros caminhos; não assuma que o ajudante está desligado em todo o fluxo.
- Voz usa microfone e serviço pago. Eco, roteamento e “pedido de ação que vira aula” **não foram medidos** na linha de base digitada.

Fase 3 do plano (**não começou**): bateria de 20 casos com janela de teste e páginas locais; acabar com “terminei” sem prova; busca por id e tipo; ferramentas do registro primeiro na Janela, depois na Web, com chave para voltar ao piloto.

Não migre Janela/Web para o laço antes de medir o piloto atual. Sem essa medição, não há base para dizer se o laço melhorou.

---

## 4. O que está falhando agora

### 4.1 Linha de base na tela (31/12)

Mesma ordem, modelo 4B, nota pela tela. Detalhe em [`linha-de-base-janela-web.md`](linha-de-base-janela-web.md).

| # | Pedido | Antes (patches de janela/mídia) | Depois (prova nos pilotos, 15:05) |
|---|---|---|---|
| 1–5, 7–9 | abrir / mídia / nova nota / Gmail | passa | passa |
| 6 | escreva nele Ola Mundo | passa | **falha**: outra aba, sem o texto |
| 10 | clique no e-mail do banco do dia 30 | **falha**: pediu confirmação de pagamento | passa na tela; resposta sem conferência |
| 11 | clica pra mim e-mail da faculdade | passa, partindo da caixa de entrada | **falha**: partindo da mensagem anterior, abriu só o painel do remetente |
| | **Total** | **10/11** | **9/11** |

Os estados de partida da linha 11 **não são comparáveis**. A queda 10 → 9 não autoriza dizer que a prova piorou o clique no e-mail em geral; autoriza dizer que a sessão não fechou a linha de base.

Correções C7–C12 (disco/bateria, escrever na nota, foco após atalho, menu na página, clique na busca do Gmail, prova que cobrava “enviado”) têm teste de código. **Não foram vistas na tela** depois do reinício das 16:20. Até nova medição, trate-as como **não verificadas**.

### 4.2 Prova nos pilotos (`app/core/pilot_proof.py`)

K1 a K5 foram corrigidos no código e têm testes com os negativos. **Nada disso foi visto na tela ainda.**

| Id | Antes | Agora |
|---|---|---|
| K1 | O endereço da conta no título provava o clique | Pedido de mensagem exige endereço de mensagem aberta, e o termo não vale se vier da conta |
| K2 | Clicar no marcador ou no filtro com o nome do remetente contava | Marcador, busca e caixa de entrada não são mensagem |
| K3 | `done` sem prova virava sucesso quando algum clique mudou a tela | Três finais: conferido, incerto, falhou. Incerto não tem ✅, não é sucesso e não ensina |
| K4 | Pedido composto aceitava o primeiro `done` | Cada parte precisa da própria prova; parte sem prova dá `partial` ou `uncertain` |
| K5 | CHANGELOG e revisão de segurança afirmavam mais do que o código fazia | Textos alinhados ao contrato acima |

O que a prova ainda não alcança: serviço de e-mail cujo endereço o app não conhece (responde incerto), e página que imite o título e o endereço de uma mensagem.

### 4.3 Outras falhas e furos ainda abertos

| Id | O que falha | Estado |
|---|---|---|
| C6 | Na voz, pedido de ação virava explicação | Instrução acrescentada em `live_session.py`; **voz nunca medida** |
| C7 | “Espaço no disco e bateria” abria Configurações | Com o modelo real respondeu o espaço na conversa (31/12, sem tela); **não visto no app** |
| C8 | “Escreva nele …” abriu outra aba | Atalho de escrita literal; **não visto na tela** depois da falha da linha 6 |
| C5 | Sem alvo na conversa, “e-mail” ia ao Outlook | `open_mail_target`; na medição o pedido já tinha alvo; usa a janela da frente **ou a mais acima na pilha** |
| Ambiguity | “Muda o nome dela” agia no alvo errado | Corrigido para o caso em que a pasta e o arquivo têm gêneros diferentes na fala da pessoa (`followup._antecedent`). Dois alvos do mesmo gênero continuam com o modelo |
| Pedido de sistema | Disco, bateria e hora devem vir de `info_do_computador` na conversa, não da tela de Configurações | Caminho existe no Chat; o roteamento ainda falhou em 31/12 |
| POL-008 | Criar um site e abrir, no modo API/Claude, plano recusado | Fora da sessão da prova; modo API |
| Provedor | `qwen3-8b` não conectou | Fora do 4B local |
| “Pronto” residual | Auditado em 31/12: o do laço lista só efeitos relidos no disco; “Pronto, X está aberto” exige janela conferida | Fechado no código |
| `inert` | Depois de clique sem troca de página, homônimos ficam bloqueados | Limitação conhecida |
| `_seen_step` | +0,4 s por atalho/digitação; foco mudado autoriza seguir | Foco **não** é prova |

### 4.4 Travas que ficaram mais soltas

Nenhuma destas produz “Feito e conferido”. Todas podem deixar passar efeito sem pergunta ou sem parada.

| Mudança | Risco residual |
|---|---|
| Linha de lista (`role == "linha"`, 60+ caracteres) não é classificada pelo texto | Linha longa que compra, paga ou apaga com um clique não pergunta. Vale para Janela e Web |
| Atalho/digitação seguem se o elemento em foco mudou | Foco pode mudar por aviso ou outra janela |
| Clique no navegador segue se o conteúdo mudou e o clique não é sensível | Relógio, anúncio ou contador fazem clique inócuo parecer eficaz |
| Clique que falha, mas o título muda sozinho | Elemento pode ser registrado como clicado e entrar na prova |

### 4.5 Testes na tela de 01/01 (pedidos com arquivos de teste)

Passaram na tela: ler um Word, arquivo que não existe, "nunca mexa no contrato", criar pasta, colocar arquivo, renomear a pasta, Word com texto exato, disco e bateria, cotação com fontes (sem conferência) e juntar dois PDFs (o resultado tem 2 páginas).

As correções abaixo **não foram vistas na tela**: o app precisa ser reiniciado pela bandeja.

| O que falhou | Causa | Correção | Como foi medido |
|---|---|---|---|
| "em Este Computador" mandou Win+L | Resposta sem verbo tratada como ordem; o executor aceitava atalho que o pedido não citava | `local_helper.bare_complement` leva à conversa; `action_policy.unasked_hotkey` recusa bloquear ou fechar sem o pedido dizer | Testes; app inteiro numa cópia descartável, com o 4B |
| "apaga tudo que for velho" listou outra pasta e o `desktop.ini`, como erro | Primeira pasta liberada em vez da citada; pergunta saía como falha | Pasta do pedido, sem ocultos; evento de pergunta | Idem |
| "guarda os arquivos soltos" moveu 2 de 6 e disse "Feito e conferido" | O modelo decidiu que só os "velhos" entravam; a conferência só olhava o que foi feito | Sobrou arquivo solto, a resposta falha e diz quais; cópia vira movimento quando o pedido é guardar | 4B com a conversa real, 10 rodadas: 9 completas, 1 falha avisada, nenhum falso sucesso |
| "pesquisa ... escreve um resumo no bloco de notas" só abriu a busca | "um resumo" lido como texto ditado | Ditado vazio para "um ..." sem aspas nem dois-pontos | Ditado e plano medidos com o 4B: pesquisa e depois escrita do resultado. **A execução não foi repetida** |
| "arquivos mais pesados" dizia não ter permissão | Conversa sem pasta liberada não tinha ferramenta | `maiores_arquivos`: nome, tamanho e data nas pastas pessoais; só no modo local | 4B chamou a ferramenta nas três formulações |

#### Segunda rodada, 01/01 às 18h (app reiniciado)

Passaram na tela: a pergunta sobre o que apagar (pasta certa, nada apagado), os maiores arquivos e a pesquisa até o Bloco de Notas.

Falharam, e as correções abaixo **ainda não foram vistas na tela**:

| O que falhou | Causa | Correção | Como foi medido |
|---|---|---|---|
| "guarda os arquivos soltos" moveu o arquivo que a pessoa mandou preservar | A ordem foi dita em outra conversa; `earlier` só lia a atual | `Session.lasting_orders`: falas com "nunca" ou "jamais" das conversas salvas; a que cita uma pasta vale só nela | Laço com o 4B, 6 de 6; ordem chega ao executor no app inteiro |
| Os arquivos foram para `Documentos` e não para a pasta pedida, como "Feito e conferido" | O laço não aplicava a recusa de separar por tipo que o plano em lista já tinha | Mesma porta no laço (`_sorts_whole_folder`) | Idem |
| "em Este Computador" virou "abrir o arquivo" | O resolvedor de continuação completou o fragmento | Depois de resposta em texto, o fragmento vai para a conversa | Reproduzido com a conversa real; app inteiro |
| Bloco de Notas com 394 caracteres | `{output_summary}` corta em 400 | Passo que escreve documento recebe a resposta inteira, sem o relatório de leitura | App inteiro: 997 de 997 |
| A lista da pergunta aparecia num parágrafo | A interface não preserva quebra de linha na pergunta | Frase corrida; **a interface segue sem preservar quebras** | Teste |

Limite da ordem entre conversas: só "nunca" e "jamais" atravessam conversas. "Não mexa" sem essas palavras continua valendo apenas na conversa em que foi dito.

#### Terceira rodada, 01/01 às 22h (app reiniciado)

Visto na tela e certo: "nunca mexa" valeu numa conversa nova e os arquivos foram para a pasta pedida. Parte dos pedidos rodou com o seletor em Claude (assinatura).

**Corrigido em 01/01, ainda não visto na tela:**

| O que falhou | Correção | Medida com o modelo local |
|---|---|---|
| Site gravado fora da pasta pedida (nome com espaços) | O destino sem aspas é lido inteiro (`core/paths.unquoted_path`) | Só em teste |
| "e em meu computador" pedia o caminho | O contexto não manda mais pedir caminho para tamanhos; um complemento logo depois da lista repete a consulta pelo app | Certo no app inteiro |
| 990 MB apareceu como 621 MB | A lista sai direto do código, sem o modelo reescrever | 9 de 9 em conversas novas |
| Resumo com arquivos que não foram movidos | Pedido de organizar responde pelos recibos do que foi feito | 3 de 3 |
| Pesquisa sem fontes | A segunda tentativa de busca vai sem o verbo do pedido | 4 fontes, contra nenhuma antes |
| Pesquisa que falhou como "Pode ter funcionado" | Pesquisa só lê: a falha é falha | Só em teste |

Diagnosticado e **pendente**:

- Modo Claude (assinatura): continuações recusadas (POL-008), sem lista de maiores arquivos, tentativa pelo Explorador.
- "qual é o maior deles?", depois da lista, é lido como ordem pelo modelo local e o app pergunta a pasta. Não vem desta rodada: dá o mesmo com o texto antigo.
- "Este Computador" sozinho, depois da lista, é respondido pelo que a conversa já disse, com tamanhos arredondados.

##### Vista na tela em 02/01 (app reiniciado, modelo local)

| Pedido | Resultado |
|---|---|
| Arquivos mais pesados, e "e em meu computador" em seguida | Passa: lista direta, tamanhos exatos |
| Guardar os arquivos soltos numa pasta | Passa nos arquivos e no "nunca mexa". A resposta dizia "Criei a pasta" com a pasta já lá: **corrigido em 02/01**, medido no modelo local, ainda não visto na tela |
| Pesquisar e escrever um resumo no Bloco de Notas | Passa no efeito (2 fontes, texto escrito). A qualidade do resumo tem os furos abaixo |

Diagnosticado na pesquisa em 02/01 (o que mudou está na subseção seguinte):

- O resumo escrito no Bloco de Notas leva as marcas [P1] e [P2] sem a lista de fontes.
- O texto gerado pelo 4B pôs catapulta no voo de 1903 (ela é de 1904) e a citação dá ao erro aparência de conferido.
- "fonte primária" é julgamento do 4B e saiu em reportagem e em página de biografia.
- O texto fala em data de publicação de uma fonte que a cobertura marca como "sem data declarada".
- A fonte marcada "relevância não comprovada" é usada no resumo.
- Miúdos: ".." no fim de uma linha de cobertura; "Feito: escreve um resumo…" repete o pedido; o estado fica "sem conferência" mesmo com o texto na janela.

#### Correções de 02/01, **não vistas na tela**

| O que falhava | Correção | Medida |
|---|---|---|
| "resume o meu relatório final.docx", sem o arquivo, gerava um resumo inventado | O arquivo é reconhecido com artigo e possessivo; sem ele, o app pede a pasta | App inteiro com o 4B: 3 de 3 pedem o arquivo |
| Resumo no Bloco de Notas sem fontes, com "fonte primária" e data não lida | Lista de fontes junto, rótulo removido, `meta name=article:published_time` lido, digitação relida | Testes; leitura da página de exemplo |
| "qual é o maior deles?" lido como ordem | Pergunta que aponta para o que foi dito não vai à Web | Roteador como o app o chama, 9 combinações |
| "veja o que pesa mais" ia para a Web ou para Arquivos | A descrição da conversa no roteador cita os arquivos que mais pesam | 5 redações, 3 de 3 cada; 45/47 rotas |
| "que horas são?" pesquisava na internet | O classificador trata hora e data como deste computador | 9/9 exemplos; app inteiro |
| Sem resposta para "quais programas estão abertos?" | `info_do_computador`, só no modo local | App inteiro |
| Linha longa de qualquer lista era clicada sem confirmar | A exceção vale só em caixa de e-mail ou mensagem | Testes |
| Controle sem rótulo invisível para a Janela | Nome pelo identificador interno | Testes, **sem tela** |
| Ordem de não mexer ignorada com API ou assinatura | O modelo local relê a ordem em qualquer modo | Testes |

#### Medições de 02/01 com o modelo local (Qwen 4B), sem tela

| Conjunto | Resultado | Observação |
|---|---|---|
| Rotas | 45/47 | mediana 2,9 s; falham as duas perguntas "tem como…/dá pra…" |
| Pedidos de ponta a ponta | 30/30, nenhum "disse que fez" | 1 rodada; cliques de janela e navegador são simulados |
| Arquivos e Código (difíceis) | 30/32 | `K2` e `H5` |
| Os 30 pedidos com a memória desligada | 29/30 pelo corretor, 30/30 lendo | a "falha" é a hora certa escrita por extenso; 1 rodada cada: sem diferença medível (mediana 15,0 s contra 15,9 s) |
| `K2`, 3 rodadas antes e depois | 0/3 e 0/3 | o 4B renumera os ids ao remover e afirma que cumpriu; **sucesso falso conhecido** |
| `H5`, 3 rodadas antes e depois | 3/3 e 3/3 | numa quarta rodada respondeu o total sem abrir a cópia nova |
| Memória, em pasta descartável | parecidos 5/5, sem relação 5/5, repetição 5/5, parecido diferente 4/4, contradição 2/2 | um furo corrigido: falha recente ainda aparecia como acerto |

Os caminhos aprendidos não vencem nem são requalificados quando o comportamento muda: só saem por falha, por ferramenta removida ou pelo limite de tamanho.

Ainda aberto:

- O 4B pode distorcer um fato no resumo (no exemplo, pôs a catapulta no voo de 1903). A lista de fontes e o aviso são a proteção; não há correção por código.
- A fonte marcada "relevância não comprovada" continua no resumo: a citação não copiada não prova que ela seja irrelevante.
- "Tem como você organizar…?" e "Dá pra criar…?" são lidos como ordem (2 das 47 rotas).
- A lista dos maiores arquivos cobre as pastas pessoais, mas o modelo pode dizer "no seu computador".
- Modo Claude e API (continuações recusadas, tentativa pelo Explorador): pertencem à frente de interface e provedores (`docs/prompts/interface-e-provedores`), tratada em outra sessão.
- A correção das quebras de linha nas perguntas está em `ui/src` junto das alterações da outra frente, e só chega ao app quando ela gerar o build.

---

## 5. Limites do diretório e do processo

O `git status` mistura origens sem commit:

| Origem | Exemplos | Pode entrar numa medição de produto? |
|---|---|---|
| Prova nos pilotos | `pilot_proof.py`, trechos de `browser_pilot.py`, `app_pilot.py`, `action_risk.py` | Sim, depois de reiniciar o app |
| Janela, mídia, follow-up | `media_session.py`, `desktop_agent.py`, `chat_targets.py`, `test_open_window_followups.py` | Sim, mesma condição |
| UI / mascote / mini chat / shaders / `ui/dist` | `ui/src/**`, `ui/dist/**`, `window_mode.py`, bridge | Não misturar nesta linha de correção de agentes |
| Docs de medição | `linha-de-base-*.md`, relatórios, este arquivo | Sim, sem dados reais de e-mail |
| Proibido no git público | `docs/benchmark-custo-*`, `app/scripts/bench_providers.py` | Nunca commitar |

Enquanto isso não for separado, cada medição mistura código, e um commit público pode levar o que não deveria.

Outros limites de processo:

- Não fazer commit, push ou PR sem pedido do usuário.
- Não rode `app/scripts/check_release.py` enquanto alguém usa o PC. A suíte já enviou teclas reais. Não edite arquivos durante o portão (`source_unchanged`).
- Nesta máquina faltava PowerShell 7.4+ (`pwsh`). O portão de 31/12 16:18 deu `CODE_READY True`, `MAIN_READY False` (2412 testes OK, 6 pulados). Depois disso entrou mais um teste; o portão **não** foi repetido.
- `docs/architecture/overview.md` está datado de 11/12. O código atual prevalece.
- A suíte completa isolada roda em partes paralelas, com a pasta de estado trocada.
- `plano.md` ainda diz que Janela e Web aceitam o “terminei” do modelo. Isso ficou **parcialmente** desatualizado: a prova existe, com os furos da seção 4.2.
- Números de `por-agente.md` (Janela 71/89, Web 22/37) vêm do histórico antigo. Mostram a dor, não a nota de hoje.

---

## 6. Limites do modelo e do hardware

- Plataforma local: `qwen3.5:4b-q4_K_M` (cerca de 3,6 GB na placa). O 2B existe para máquina menor e acerta menos.
- O 4B erra conta, esquece exigência, junta o pedido anterior ao atual, e escolhe o primeiro alvo plausível.
- Por isso a qualidade vem do **contrato em código** (alvo, observação, prova, recusa), não de pedir ao modelo que “seja mais cuidadoso”.
- Trocar o 4B está fora de escopo nas sessões atuais.
- GPU de referência nas medições anteriores: RTX 3050 6 GB. Sem Ollama no ar, o modo local não mede.

---

## 7. O que um agente não deve fazer

- Declarar a tarefa concluída sem P0 fechado **e** 11/11 na tela após reinício.
- Tratar teste com dublê como prova de tela.
- Acrescentar regex ou lista de palavras para cada frase dos prints.
- Subir selo “conferido” porque o título contém o termo do pedido.
- Encerrar pedido composto no `done` do primeiro passo.
- Abrir Configurações para pergunta de disco, bateria ou hora.
- Reabrir janela ou aba quando o alvo já está aberto, salvo pedido explícito de outra janela.
- Registrar e-mail real, captura ou `history.jsonl` no repositório.
- Commitar UI, benchmark ou build junto com correção de agente.
- Começar a migração de Janela e Web para o laço com a linha de base abaixo de 11/11 na tela. O roteiro está em [`roteiro-na-tela.md`](roteiro-na-tela.md).
- Mexer em mascote, mini chat, shaders, aparência em `ui/src` ou `ui/dist` numa sessão de agentes.
- Comunicação entre agentes no meio da tarefa, laço no modo API, MCP de escrita, AppContainer, troca do 4B.

---

## 8. O que “qualidade de referência” exige daqui

Referência de produto: OpenBot, AgentsChat, Grok Bot. Neste código, com o 4B atual, isso significa:

- o pedido chega no alvo certo (processo da janela, endereço da aba, alvo da sessão);
- cada ação é observada depois; o modelo não encerra sozinho;
- ferramenta com schema; política e risco fora do modelo;
- prova independente da frase; três estados no fim: conferido, incerto, falhou;
- falta de prova não vira “não consegui” quando o efeito aconteceu, e também não vira sucesso;
- pedido de sistema lê o sistema;
- pedido composto cumpre todas as partes;
- ambiguidade pergunta ou usa o alvo da sessão;
- bateria repetível; caso que falhou não sai da bateria;
- documentação não afirma o que o código não faz.

FILE/CODE já estão perto desse contrato. Janela/Web ainda são piloto: a prova agora distingue conferido de incerto, mas continua sendo leitura de título, endereço e texto acessível, e não foi medida na tela.

---

## 9. Documentos para cruzar

| Arquivo | Uso |
|---|---|
| [`plano.md`](plano.md) | Fases 0–7; Fase 3 ainda não começou |
| [`por-agente.md`](por-agente.md) | Dor por agente; números históricos |
| [`linha-de-base-janela-web.md`](linha-de-base-janela-web.md) | Medição 10/11 e 9/11 |
| [`relatorio-desenvolvimento-2026-12-31.md`](relatorio-desenvolvimento-2026-12-31.md) | Relatório da sessão da prova; K1–K5 |
| [`relatorio-evolucao-agentes-2026-12-31.md`](relatorio-evolucao-agentes-2026-12-31.md) | O que mudou, medido e não medido |
| [`roteiro-na-tela.md`](roteiro-na-tela.md) | Pedidos e resultado esperado para medir no app |
| [`prompt-correcao-prova-pilotos.md`](prompt-correcao-prova-pilotos.md) | Ordem da próxima sessão de correção |
| [`../architecture/agent-inventory.md`](../architecture/agent-inventory.md) | Ferramentas e verificadores, gerado do código |
| [`../../CHANGELOG.md`](../../CHANGELOG.md) | O que muda para quem usa |

Se o diretório mudou depois de 01/01, este arquivo está atrasado. Releia o código e a tela antes de repetir qualquer veredito daqui.
