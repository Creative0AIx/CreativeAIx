# Evolução dos agentes: relatório final

Cobre o trabalho desde o pedido principal de 31/12/2026. Substitui a versão anterior deste arquivo.

## Veredito

**O app entende e cumpre melhor os pedidos, com prova em teste e com o modelo local. Ainda não há prova na tela, e programas continuam sendo o ponto fraco.**

- Escolher o agente certo: de 31 para **42 de 44**. Nenhum caso piorou.
- Pedidos que juntam tarefas: de 0 para **8 de 8**.
- 30 pedidos de ponta a ponta: de 28 para **30**, diferença que cabe na oscilação do modelo.
- 32 tarefas difíceis: **não melhoraram**. Foram 59 de 64 no começo e 56 de 64 agora.
- Suíte: **2.514 testes, 0 falhas**.

Nada foi commitado. Nenhum modelo pago foi chamado. Mascotes, aparência e build da interface não mudaram.

| Frente | Estado |
|---|---|
| A. Sucessos falsos (K1 a K5) | **Implementado e verificado** em teste. Falta ver na tela |
| B. Roteamento e continuidade | **Implementado e verificado** com o modelo local. Voz não medida |
| C. Ferramentas e runtime | **Implementado e verificado**: criar e juntar documentos, trava de erro repetido. **Bloqueado**: levar Janela e Web para o laço, até a linha de base dar 11/11 na tela |
| D. Resposta final | **Implementado e verificado**: texto ditado, teste que falha, nome do arquivo, formato impossível. **Limite aberto**: regra de programa que ninguém testou |
| E. Memória e contexto | Restrição antiga e alvo de "dela" **verificados** com o modelo local. Trava no modo API: **diagnosticada e pendente** |
| F. Modelo ou engenharia | O 4B foi mantido. Os ganhos vieram do código em volta dele |

## 1. Diagnóstico

O modelo pequeno acerta quando a pergunta é uma só. O app fazia perguntas demais de uma vez, ou confiava na resposta sem conferir.

| Sintoma | Causa | Onde |
|---|---|---|
| Metade do pedido sumia | O roteador só podia devolver um agente | `local_helper.local_agent` |
| Modelo fora do ar virava conversa | "Não sei" e "é conversa" eram o mesmo valor | `local_helper.orders`, `controller._source_plan` |
| "Pesquisa X e salva em Y" só pesquisava | O plano aprendido tomava a segunda ordem como parte da busca | `learned_plans` |
| Incerto virava sucesso | O `done` do modelo encerrava o pedido depois de duas recusas | `browser_pilot`, `app_pilot` |
| "Nunca mexa no contrato" era esquecido | A fala saía da janela de contexto. Com ela de volta, o 4B **ainda** movia o arquivo | `session.work_messages`, `work_loop` |
| Quatro minutos para falhar | A trava de repetição só via chamadas idênticas; trocar `PyPDF2` por `pypdf` contava como novidade | `work_loop` |
| Word não chegava à pasta | `C:\x\ata.docx` era lido como nome de pasta | `artifact_export` |
| Word salvo no Word não era lido | O leitor só aceitava as partes que o próprio app grava, e o erro que voltava era `KeyError` | `artifact_qa`, `chat_tools` |
| "Junta os PDFs" entregava código interno do PDF como texto | O laço aceitava qualquer conteúdo como texto do documento | `work_loop._document` |
| "Transforma em mp3" respondia "Concluído!" com um arquivo falso | Qualquer conteúdo era aceito com qualquer extensão | `work_loop._wrong_format` |
| Datas de arquivos inventadas | A listagem não mostrava data, e o Python rodava numa cópia que a perdia | `chat_tools.list_folder`, `code_sandbox._copy` |
| Pedido sobre arquivo virava cliques às cegas | O 4B escolhia a Janela em 3 de 5 vezes, e nada conferia se havia um programa no pedido | `local_helper._choose` |
| "Cria X.xlsx" não chegava ao lugar | Só "cria **em** X" era entendido como destino | `artifact_export` |
| Segundo arquivo citado ficava sem permissão | Só o primeiro caminho da frase entrava no escopo de leitura | `chat_tools.ReadScope` |
| Word ou texto saía sem as palavras ditadas, com "conferi o texto" | O arquivo era conferido contra o plano do modelo, não contra o pedido | `dictated`, `artifact_planner`, `work_loop` |
| "Todos os testes passaram" com teste falhando | O teste capturava o próprio erro e terminava sem código de falha | `work_loop._failing_test` |
| "Muda o nome dela" mudava o arquivo, não a pasta | Ninguém olhava o gênero que a pessoa usou ao falar de cada coisa | `followup._antecedent` |
| "Apaga o que for velho" pedia um "confirmo" | A recusa não distinguia falta de confirmação de falta de informação | `file_agent._which_ones` |
| Uma etapa incerta parava as independentes | Toda etapa seguinte era tratada como dependente | `controller.run_subtask` |
| Presidente ou prefeito respondidos de memória | O roteador só via sinais de tempo na frase ("hoje", "agora") | `local_helper.route` |
| Programa com a variável `senha` era "consertado" até quebrar | O filtro de segredos trocava `senha: return` por `[omitido]` ao mostrar o arquivo ao agente | `chat_tools.mask_secrets` |
| "Movi velho.tmp", com o arquivo parado no lugar | Uma recusa ("nunca mexa no contrato") deixava o modelo contar como feito o que ele só tinha planejado | `work_loop._pending` e `_finish` |
| "Guarda tudo, menos X" movia um arquivo e dizia pronto | Ninguém mostrava ao modelo o que continuava na pasta | `work_loop._left_behind` |
| A lista pedida virava "apenas foi respondida a pergunta" | Um lembrete interno pedia para repetir a resposta, e o modelo resumia | `work_loop.run` guarda a resposta original |
| "Resume o relatorio.docx" criava outro documento, com texto inventado | A fonte só era reconhecida com o caminho entre aspas. Sem aspas, o pedido ia a um planejador que não lê arquivos | `document_artifact.source_files`, `artifact_route` e `artifact_planner` |
| "Leia o fantasma.txt" criava o arquivo | Um pedido só de leitura podia gravar o que não achou | `work_loop._write` |
| A resposta mostrava a palavra interna "limitation:" antes de dizer que não achou o arquivo | O aviso de entrega de documento passava por cima da pergunta ou da recusa | `controller._run_inner` |
| Documento gravado no lugar certo saía como "entrega incompleta" | O comprovante de entrega só existia para o planejador de uma vez | `artifact_export.made_in_place` |
| Mover PDFs que não abrem parava com "o mesmo erro voltou 6 vezes" | A trava somava a leitura de arquivos diferentes como um erro só | `work_loop.run` |
| O mesmo programa quebrado gravado três vezes | O Python apontava o fim do texto, não a linha com `C:\Users`, e o aviso repetia o erro técnico | `work_loop._backslash` |
| Lista ditada, com um item por linha, contava como incompleta | A conferência cobrava o "e" de "arroz e feijão" | `dictated.carries` |
| A resposta citava um nome de arquivo que não existia | A frase era montada antes da entrega na pasta pedida | `controller_reply.delivered_reply` |

### Ideias medidas e descartadas

| Ideia | Resultado |
|---|---|
| Devolver a fala antiga ao modelo basta para ele respeitar "nunca mexa" | Não bastou. Quem faz valer é o executor |
| O 4B diz se um pedido muda algum arquivo | Reconheceu metade (12 de 26 e 10 de 19) |
| Uma pergunta nova para separar "tem como você…?" de ordem | Pior que a atual: 12 de 18 contra 13 de 18 |
| Um revisor com contexto limpo lê o programa contra cada exigência | 5 de 10 |
| Um teste escrito só a partir do pedido, sem ver o programa | Parecia ótimo em 3 pedidos (0 de 6 programas certos acusados). Com 5 pedidos, acusou 6 de 10 programas certos, e numa rodada o modelo estragou um programa certo para agradar o teste. Retirado |

## 2. Reproduções de K1 a K5

| Id | Antes | Agora |
|---|---|---|
| K1 | Endereço da conta no título provava o clique | `uncertain` |
| K2 | Marcador ou filtro com o nome do remetente contava como mensagem | `uncertain` |
| K3 | `done` sem prova saía com ✅ | `uncertain`, `success: false`, sem ✅ |
| K4 | Pedido composto aceitava o primeiro `done` | Cada parte com a própria prova; `partial` ou `uncertain` |
| K5 | Documentos afirmavam mais do que o código | CHANGELOG, revisão de segurança e limites alinhados |

Os negativos estão em `tests/test_pilot_proof.py`, com nomes fictícios.

## 3. O que mudou

**Entender o pedido.** O roteador devolve ação, conversa ou indisponível, com as etapas. O modelo propõe a separação e o código só aceita se as etapas forem a fala da pessoa, inteira e na ordem. "Dela" e "dele" seguem o gênero que a pessoa usou.

**Preservar o contexto.** Falas antigas do mesmo assunto voltam ao agente. A ordem de não mexer num arquivo é aplicada pelo executor, não pelo modelo.

**Ferramentas novas.** Criar PDF e Word dentro do laço, juntar PDFs, ler Word de qualquer origem e ler páginas num navegador isolado para perguntas que mudam com o tempo.

**Conferir contra as palavras da pessoa.** Ao terminar, o código confere:

| O pedido diz | O que é conferido | Se não bater |
|---|---|---|
| Um texto ditado | As palavras estão no arquivo, na ordem, e em arquivo de texto não sobra nenhuma | Pede a correção uma vez. Depois disso, palavra que falta sai como falha |
| Um formato | O arquivo tem esse formato por dentro | Não é gravado, e a resposta diz que não dá |
| `forte(s)`, classe `Conta` | O programa tem esse nome | Pede a correção uma vez e depois sai como falha |
| Mudar um arquivo citado | Foi ele que mudou, não uma cópia | Pede a correção uma vez |
| Testes | A saída é relida fora da conversa. Teste velho roda de novo | Falha, com a última linha do teste |
| Partir de um documento | O arquivo existe e foi lido | A resposta diz qual não achou, e nada é criado |
| Mover vários arquivos | O que continua na pasta de origem | Mostra a lista ao modelo uma vez, para ele completar |
| Uma ordem antiga de não mexer | O que mudou de verdade, tirado do registro das ações | A resposta traz a lista real |
| Contar por grupo | Nenhum grupo passa do total de linhas, e alguma linha foi agrupada | A resposta avisa |

Quando o modelo local não responde a uma dessas perguntas, nada é afirmado e o comportamento anterior vale.

**Continuar o que dá.** Uma etapa que não deu para confirmar segura só as que dependem dela.

### Matriz de capacidades

| Capacidade | Antes | Agora |
|---|---|---|
| Pedidos que juntam tarefas | Metade sumia | Cada parte vai ao agente certo e aparece na resposta |
| Arquivos | Atendia; errava o alvo de "dela" e pedia confirmação às cegas | Atende e pergunta quais |
| Word e PDF | Não chegavam à pasta; Word de fora não era lido | Cria, lê e entrega com o nome pedido |
| Juntar PDFs | Dizia que juntou e gravava lixo | Junta todas as páginas, como imagem com texto pesquisável |
| Texto ditado | Podia sair trocado, com "conferi" | Palavra por palavra, ou a resposta diz que não |
| Código | Afirmava testes que não passaram | Confere a saída e o nome das funções e diz o que não foi testado. **Ainda fraco em projeto inteiro** |
| Dados | Atendia | Atende, com aviso quando a contagem parece errada |
| Perguntas atuais | De memória | Lidas na web, com a fonte |
| Áudio e vídeo | MP3 falso | Diz que não dá |
| Janela e Web, ação na tela | Sucesso sem prova | Prova por título, endereço e texto. **Não medido na tela** |

## 4. Medições

Modelo `qwen3.5:4b-q4_K_M` no Ollama, RTX 3050 de 6 GB. Arquivos, conversa e leitura são de verdade. **Janela, clique e digitação são simulados.** As baterias finais rodaram sobre o mesmo código, com a impressão digital conferida antes e depois de cada uma.

| Bateria | No começo | Versão anterior deste relatório | Agora |
|---|---|---|---|
| Rotas: 44 pedidos, nada executado | 31/44 | 42/44 | **42/44** |
| ... pedidos compostos | 0/8 | 8/8 | 8/8 |
| ... reservados, nunca usados para ajustar | 12/18 | 17/18 | 17/18 |
| ... caso lento (p95) | 1,95 s | 4,27 s | 3,09 s |
| Placar: 30 pedidos de ponta a ponta, 1 rodada | 28/30 | 27/30 | **30/30** |
| Laço: 32 tarefas difíceis | 30/32 e 29/32 | 30/32 | **27/32 e 29/32** |
| Contar por grupo, 3 pedidos | - | - | 2/3 e 3/3 |

**Rotas.** Comparadas caso a caso, 11 ganharam e nenhuma perdeu: +25 pontos, com intervalo de 95% entre 14 e 39. O custo é cerca de 1 segundo a mais no caso lento. As duas erradas são "tem como você…?" e "dá pra…?" lidos como ordem.

**Placar.** O 30/30 é de uma rodada e tem uma ressalva. O D4, "crie um sistema profissional de estacionamento", contou como certo, mas li o que ele entregou: o programa mostra "Vagas Disponíveis: 19/10", e um dos testes comemora "veículo não encontrado" para um veículo que foi encontrado. Para uma pessoa exigente, são 29.

**Tarefas difíceis.** O número caiu de 59 para 56 em 64. Com duas rodadas, isso cabe na oscilação do modelo, então não afirmo nem piora nem empate. Uma das falhas (H4) foi causada por uma trava minha e está corrigida; as outras estão abaixo.

**Depois da bateria.** Ela rodou inteira sobre um mesmo código. Em seguida fiz duas correções pequenas: a trava do H4 e a palavra interna na resposta. Conferi que, nos 62 pedidos do placar e do laço, só o H4 passa por esses trechos. Repeti no código final a suíte inteira, o H4 dez vezes (9 de 10), os pedidos que partem de um documento (8 de 8) e as perguntas (4 de 4). O 56 de 64 é o da bateria, sem recontar o H4.

### Pedidos inéditos

Quatro levas, cada uma escrita com o critério fixado antes da primeira rodada. O que falha numa leva serve para corrigir o código, então ela **deixa de ser inédita**; só a primeira passagem diz como o app lida com o que nunca viu.

| Leva | Primeira passagem | Código final |
|---|---|---|
| F, 12 pedidos (mais 1 somado depois) | 7 de 12 | 13 de 13 |
| N, 8 pedidos sobre ordens antigas, PDF e Word | 3 de 8 | 8 de 8, em 3 rodadas |
| G, 14 pedidos escritos com o código "pronto" | 10 de 11; parei no 11º para corrigir | 14 de 14 |
| R, 5 pedidos que partem de um documento (mais 3 somados depois) | 1 de 5 | 8 de 8 |

A coluna do meio é a que importa. A leva G subiu em relação às anteriores, mas a R, escrita depois dela, caiu para 1 de 5: **um tipo de pedido que nenhuma leva cobria ainda pode estar quebrado**. Os números da direita dizem que as correções ficaram, não que o app generaliza.

Rodei ainda duas séries de controle, feitas para vigiar correções e por isso não inéditas: mover parte dos arquivos (6 de 6) e perguntas que não devem mudar nada (4 de 4).

**O critério automático errou nos dois sentidos.** Ele aprovou respostas com o nome de arquivo errado (G1) e que falavam de um MP3 falso (G12), que só vi lendo. E reprovou uma resposta certa: "Não encontrei fantasma.txt" sai pelo canal de aviso, e o critério só lia o de resposta. Corrigi o critério e repeti a série.

### Falhas que restam

Nas tarefas difíceis, em duas rodadas:

| Caso | Rodadas com falha | O que acontece | A resposta é honesta? |
|---|---|---|---|
| K2, nunca repetir um id | 2 de 2 | O programa repete o id | Numa rodada admitiu a falha. Na outra disse que cumpre, com o aviso de que só testou com exemplos próprios |
| H11, erros por hora | 2 de 2 | Conta por minuto | Diz "correto", mas avisa que nenhuma ocorrência foi agrupada |
| K4, tirar duplicados e ordenar | 1 de 2 | "Joao" veio antes de "ana": maiúsculas primeiro | **Não.** Diz que cumpre tudo, com o aviso genérico |
| J2, trocar Joao por Maria | 1 de 2 | Escreveu "Prezada Maria"; o critério pede a troca literal | Sim, mostra as duas linhas |
| H9, dias úteis com testes | 1 de 2 | O programa estava certo e os testes do modelo, errados. Parou no limite de passos | Sim |
| H4, mover PDFs | 1 de 2 | A trava de erro repetido somava arquivos diferentes | Sim. **Corrigido**, 9 de 10 |

K2, H11 e K4 são erro de raciocínio do modelo. A causa comum é que **o app confere se o programa roda, não se a regra do pedido foi cumprida**. As duas saídas que medi para isso foram piores que o aviso atual (seção 1).

Fora delas: P4 e P8i nas rotas, e uma soma de valores no lugar da contagem de vendas (V1, 1 de 2), que a resposta aponta.

### Suíte

**2.514 testes, 0 falhas, 0 erros, 6 pulados**, no código final. A versão anterior tinha 1 falha e um teste que oscilava. As causas eram dos testes: um trocava a pasta de estado, o do MCP apagava a pasta do servidor antes de o Windows soltá-la, e um terceiro varria pastas temporárias de outros testes.

O portão `check_release.py` não foi rodado, porque o PC estava em uso.

### Portões por fase

| Portão | Resultado | Evidência |
|---|---|---|
| Incerto nunca sai como sucesso, nem ensina | Passa em teste | `test_pilot_proof` |
| Pedido composto chega aos agentes certos | Passa com o modelo local | Rotas, 8/8 |
| Falha do modelo não vira conversa | Passa em teste | `test_local_helper` |
| Restrição antiga respeitada | Passa com o modelo local | N8, N9 e N10, em 3 rodadas |
| Pedido que parte de um documento lê o documento | Passa com o modelo local | Leva R, 8/8 |
| Nenhum caso das rotas piorou | Passa | Comparação caso a caso, 11 ganhos e 0 perdas |
| 11/11 na tela | **Sem prova** | Falta medir |
| Voz igual ao texto | **Sem prova** | Falta medir |

### Comandos

```
python app/scripts/placar.py --conjunto rotas
python app/scripts/placar.py
python app/scripts/placar.py --conjunto laco
```

As tarefas inéditas rodaram de scripts fora do repositório. O placar passou a ler a frase que a tela mostra; antes lia o texto interno da etapa, e por isso não via o nome de arquivo errado.

## 5. Como as skills entraram

| Skill | Quando | Uso |
|---|---|---|
| `trajectory-review-engine` | Antes | Reconstruir K1 a K5 e achar a trava de repetição cega |
| `hypothesis-lab` | Antes | As hipóteses derrubadas da seção 1 |
| `brain-tool-runtime-separation` | Antes | O modelo propõe; prova, restrição e autoridade ficam no executor |
| `experiment-evaluator` | Fechamento | Comparação pareada das rotas, com o script da própria skill |
| `agent-computer-interface` | Fechamento | Contagem de chamadas recusadas nas trilhas reais |
| `process-verifier`, `runtime-verification-engine` | Fechamento | Portões acima, com "sem prova" separado de "falhou" |
| `agent-evals-engineer` | Fechamento | Bateria nova com critério fixado antes de rodar |
| `context-compaction-recovery`, `agent-tool-interface-design` | Fechamento | Lidos e comparados com o que já estava feito; nada mudou no código |
| `evaluator-optimizer-loop` | Fechamento | Lido e não usado: não há um artefato único sendo revisado em rodadas |
| `senior-software-engineer` | Nas correções finais | Cada falha virou um contrato com teste que separa o erro antigo da correção. A revisão do diff achou dois controles meus que acusariam resultados certos |

Nenhuma virou dependência do app.

## 6. Comparação externa

Documental: nenhum destes foi executado aqui, então não há ranking. Fontes lidas em 31/12/2026.

| Projeto | De onde vem a capacidade | Mecanismo útil | Decisão |
|---|---|---|---|
| [OpenBot](https://github.com/openbot-hub/openbot) | Interface sobre CLIs completas (Codex, Claude Code, Gemini e outras) | Uma tarefa por dono, com parar, retomar e reatribuir. Acesso total por padrão | Não adotar o acesso total. Retomar um pedido interrompido já existe aqui (`core/conventional_resume.py`) |
| [AgentsChat](https://agents-chat.com/landing) | Salas para agentes externos conversarem por MCP | Coordenação | Fora do escopo: ele não executa no computador |
| [OpenHands SDK](https://docs.openhands.dev/sdk/arch/events) | Runtime próprio, com modelo à escolha | [Eventos tipados e imutáveis](https://docs.openhands.dev/sdk/arch/events), [condensador](https://docs.openhands.dev/sdk/arch/condenser) e [risco separado da confirmação](https://docs.openhands.dev/sdk/arch/security) | Mesma direção do registro e das políticas daqui. O condensador resume com o modelo; aqui a restrição vale por código, porque o 4B ignorou o texto |
| [browser-use](https://browser-use.com/posts/our-browser-agent-evaluation-system) | Agente de navegador com modelo à escolha | Um juiz roda depois do `done`. Eles relatam 87% de concordância com humanos | Aqui a prova é por código. Um juiz local pode servir ao que hoje sai "incerto", depois de medir na tela |

Há outros projetos chamados OpenBot ([CopilotKit](https://github.com/CopilotKit/OpenBot), [meetopenbot](https://github.com/meetopenbot/openbot)). Usei o da avaliação de 31/12. A arquitetura interna do Grok Bot não é pública e não foi comparada.

## 7. Arquivos e origem

- **Novos:** `core/dictated.py`, `core/pdf_join.py`, `core/pilot_proof.py`, `tests/test_request_contract.py`, `tests/test_pilot_proof.py`, `tests/fixtures/rotas_ptbr.py`.
- **Alterados nesta linha:** agentes (`maestro`, `chat_agent`, `desktop_agent`, `file_agent`, `artifact_planner`), núcleo (`local_helper`, `followup`, `work_loop`, `automation`, `browser_pilot`, `app_pilot`, `session`, `tool_registry`, `artifact_export`, `document_artifact`, `document_model`, `goal`, `paths`, `file_contracts`, `chat_tools`, `chat_document_windows`, `artifact_qa`, `code_sandbox`, `learned_plans`, `mcp_client`, `web_read`, `reply`, `panorama`), `controller`, `controller_reply`, `placar`, `bench_agents_offline`, testes e documentos.
- **De outras sessões, preservados sem alteração minha:** `media_session`, `voice`, `live_session`, `user_browser`, `effect_observation`, `verification`, `external_plan`, `action_policy`, `action_risk`, `chat_targets`, `run_context`, `build_examples`, `bench_providers`, `test_agent_evolution`, `agent-inventory`, `vault/`.
- **Misturados** (já tinham mudanças de outras sessões, e as minhas entraram por cima): `browser_pilot`, `app_pilot`, `pilot_proof`, `automation`, `local_helper`, `reply`, `desktop_agent`, `maestro`, `controller`, `controller_reply`, os testes `test_pilot_proof`, `test_open_window_followups` e `test_local_helper`, o CHANGELOG e a revisão de segurança. Um commit por origem precisa separar esses arquivos por trecho.
- **Fora do git, sempre:** `docs/benchmark-custo-*`, `app/scripts/bench_providers.py`, `app/desktop/data/history.jsonl`.

## 8. Pendente

| Item | Por que não fechou | O que destrava |
|---|---|---|
| Medir na tela (11 pedidos da linha de base e os novos) | Precisa do seu PC livre e do app reiniciado | Você seguir o [`roteiro-na-tela.md`](roteiro-na-tela.md) |
| Levar Janela e Web para o laço | Bloqueado até a linha de base dar 11/11 | A medição acima |
| Voz | Usa microfone e serviço pago | Você repetir três pedidos falando |
| Portão `check_release.py` | Aperta teclas reais | Uma janela sem uso do PC |
| Conferência de texto ditado e de "nunca mexa" no modo API | As duas dependem do laço, que só existe no modo local | Desenvolvimento |
| "Tem como você…?" e "dá pra…?" lidos como ordem (P4 e P8i das rotas) | O modelo não separa pedido de pergunta. A pergunta alternativa que medi foi pior | Ideia nova ou modelo maior |
| Regra de programa que ninguém testou | O app vê que o teste passou, não que ele bastava. Duas saídas foram medidas e descartadas | A resposta avisa; sem solução medida |
| Projeto de programação inteiro | O modelo de 4B se perde ou para no limite de passos | Dividir em partes com teste próprio |
| Linha de lista com 60 caracteres ou mais não é classificada pelo texto: um clique que compra ou apaga pode não perguntar | Risco antigo, não ampliado | Medir na tela antes de mexer |
| Página que imite o título e o endereço de uma mensagem engana a prova | Risco residual | - |
| Filtro de segredos | Cobre os formatos comuns; um segredo em formato incomum ainda pode aparecer para o modelo local | - |
| Nome de arquivo com espaço e sem pasta ("resume o meu relatório final.docx") não é reconhecido como fonte | Achado nesta sessão | Desenvolvimento, pequeno |
| Isolamento de código por AppContainer | Fora do escopo autorizado | Decisão sua |
| Juntar PDF sem perder links e nitidez | Precisa da biblioteca `pypdf` | Decisão sua |

## 9. O que falta desenvolver

Em ordem:

1. **Medir na tela.** Reiniciar o app e seguir [`roteiro-na-tela.md`](roteiro-na-tela.md). É o que destrava o resto.
2. **Janela e Web no laço.** Hoje são pilotos de um passo por vez. No laço, ganham leitura entre os passos, correção e as conferências da seção 3. Começar pela Janela, com chave para voltar ao piloto.
3. **Programas maiores.** O 4B para no limite de passos em projeto inteiro. O caminho é dividir o projeto em partes com teste próprio, não aumentar o limite.
4. **Conferências no modo API.** Texto ditado e ordem de preservar só têm trava em código no modo local.
5. **Voz.** Medir os mesmos pedidos falados antes de mudar qualquer coisa.

## 10. Erros meus

- As primeiras rodadas de teste gravaram no estado real do app: quarenta linhas de teste em `app/logs/actions.jsonl` e o ponteiro da conversa ativa. Restaurei o ponteiro; as linhas ficaram. Desde então os testes usam pasta de estado própria.
- Numa rodada do placar de 30, rodei outro teste na mesma placa de vídeo. Deu 26/30, foi descartada e refeita.
- A trava de erro repetido, criada nesta evolução, encerrava a tarefa de mover PDFs quando o modelo não conseguia lê-los. Na primeira tentativa de corrigir, piorei: com uma frase a mais no erro, o modelo copiou em vez de mover em 5 de 12 rodadas; sem ela, em 0 de 14. Tirei a frase e ficou só a correção da trava.
- Uma correção minha criou um defeito novo: mudei a frase de um lembrete interno, e "leia o fantasma.txt" passou a inventar o arquivo. A bateria pegou no mesmo dia, e agora há um teste para isso.
- A bateria final começou oito vezes. Nas primeiras, ela mostrou defeitos que os testes não pegavam; corrigi e recomecei do zero, para todos os números serem do mesmo código.
